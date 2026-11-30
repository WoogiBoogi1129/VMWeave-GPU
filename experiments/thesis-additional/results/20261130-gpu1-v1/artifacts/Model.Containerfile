FROM localhost/vmweave-rnn-builder:validated
RUN apt-get update && apt-get install -y --no-install-recommends libnuma1 python3-pip && rm -rf /var/lib/apt/lists/*
RUN python3 -m pip install --no-cache-dir --no-deps torchvision==0.22.1 && python3 -m pip install --no-cache-dir pillow packaging
