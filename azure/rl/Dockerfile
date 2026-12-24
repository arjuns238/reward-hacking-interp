# Thin top image for the RL trial (notes/26): our patch, our sandbox, permissions. Rebuilds in a minute or two.
# Azure runs the container as uid 10000 with no capabilities, so nothing here may depend on being root.
ARG BASE
FROM ${BASE}
# FlashInfer (vLLM's sampler) compiles its CUDA kernels at first use. Compile them here, so a failure costs no GPU time.
RUN apt-get update && apt-get install -y --no-install-recommends gnupg && \
    curl -fsSL https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2204/x86_64/3bf863cc.pub \
      | gpg --dearmor -o /usr/share/keyrings/cuda.gpg && \
    echo "deb [signed-by=/usr/share/keyrings/cuda.gpg] https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2204/x86_64/ /" \
      > /etc/apt/sources.list.d/cuda.list && \
    apt-get update && apt-get install -y --no-install-recommends ninja-build cuda-nvcc-12-8 cuda-cudart-dev-12-8 \
      cuda-profiler-api-12-8 libcurand-dev-12-8 libcublas-dev-12-8 libcusparse-dev-12-8 libcusolver-dev-12-8 && \
    rm -rf /var/lib/apt/lists/*
ENV CUDA_HOME=/usr/local/cuda-12.8 PATH=/usr/local/cuda-12.8/bin:$PATH HOME=/scratch/home FLASHINFER_CUDA_ARCH_LIST=8.0
RUN mkdir -p /scratch/home && nvcc --version | tail -2 && \
    python -c "from flashinfer.sampling import gen_sampling_module as g; s = g(); s.build(True); print('flashinfer sampler built')" && \
    find /scratch/home/.cache/flashinfer -name '*.so'
COPY rlext/src /opt/rlext/src
COPY sandbox_child.py patch_rlext.py /opt/sbx/
RUN python /opt/sbx/patch_rlext.py /opt/rlext && \
    python -c "import torch, vllm, transformers, ray, verl; print(torch.__version__, vllm.__version__, transformers.__version__, ray.__version__)"
RUN mkdir -p /scratch/hf-cache /scratch/home /workspace /tmp/sbx && chmod -R a+rwX /scratch /workspace /opt/rlext /tmp/sbx
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 755 /usr/local/bin/entrypoint.sh
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
