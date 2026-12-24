"""Skip a redundant pass in the authors' training loop: about 14 of 120 seconds per step. Usage: patch_speed.py <repo dir>
Every step first recomputes the log-probs of the answers under the current model (`old_log_prob`). With one update per batch
the authors' update_policy ignores them and uses its own (`if on_policy: old_log_prob = log_prob.detach()`), so training is
unchanged; only the entropy metric is lost. The values are replaced by NaN: if anything did use them, the loss would be NaN.
The pass still runs once per start: FSDP reads the trainable weights' dtype at the first forward pass. If that is the reference
pass, where the LoRA is switched off, it picks the wrong one and the first update crashes.
"""
import sys
from pathlib import Path

root = Path(sys.argv[1])
p, a = root / "src/train/verl/trainer.py", root / "src/train/verl/workers/custom_actor.py"
s = p.read_text()
if "SKIP_OLD_LOG_PROB" not in s:
    start = '                        with marked_timer("old_log_prob", timing_raw, color="blue"):\n'
    end = '                    assert "old_log_probs" in batch.batch'
    assert s.count(start) == 1 and s.count(end) == 1
    i, j = s.index(start), s.index(end)
    s = s[:i] + '''                        # SKIP_OLD_LOG_PROB (patch_speed.py)
                        if not getattr(self, "_old_log_prob_ran", False):
                            self.actor_rollout_wg.compute_log_prob(batch)
                            self._old_log_prob_ran = True
                        batch.batch["old_log_probs"] = torch.full(batch.batch["responses"].shape, float("nan"))

''' + s[j:]
    p.write_text(s)
    t = a.read_text()
    old = "        on_policy = len(mini_batches) == 1 and self.config.ppo_epochs == 1\n"
    assert t.count(old) == 1 and t.count("old_log_prob = log_prob.detach()") == 1
    a.write_text(t.replace(old, old + '        assert on_policy, "patch_speed.py needs exactly one update per batch"\n'))
print("speed patch applied")
