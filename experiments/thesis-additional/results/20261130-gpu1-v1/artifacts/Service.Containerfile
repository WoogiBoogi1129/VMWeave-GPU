FROM localhost/thesis-model-env:20261130
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless && rm -rf /var/lib/apt/lists/*
RUN python3 -m pip install --no-cache-dir --no-deps torchserve==0.12.0 torch-model-archiver==0.12.0 && python3 -m pip install --no-cache-dir psutil future enum-compat pyyaml requests
