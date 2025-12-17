FROM python:3.12

# Install system dependencies for GPU
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    ocl-icd-libopencl1 \
    && rm -rf /var/lib/apt/lists/*

RUN apt-get update -y && \
    apt-get install build-essential cmake pkg-config -y

WORKDIR /app

# Create a writable config directory for Ultralytics
RUN mkdir -p /root/.config/Ultralytics && chmod 777 /root/.config/Ultralytics

# Set environment variable for Ultralytics config
ENV YOLO_CONFIG_DIR=/tmp/Ultralytics

# Configure pip for better performance
RUN pip config set global.timeout 120
RUN pip config set global.retries 10

# Install CUDA-enabled PyTorch first (large package)
RUN pip3 install torch torchvision --index-url https://download.pytorch.org/whl/cu126 --timeout 100 --retries 5

# Install other large packages separately
RUN pip install ultralytics --timeout 120 --retries 5
RUN pip install opencv-python --timeout 120 --retries 5
RUN pip install mediapipe --timeout 120 --retries 5

# Install remaining requirements
COPY ./requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt --timeout 120 --retries 10

# Install onnxruntime-gpu separately if needed
RUN pip install onnxruntime-gpu --timeout 120 --retries 5

COPY . .

CMD ["gunicorn", "main:app", "--workers", "4", "--worker-class", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8001"]