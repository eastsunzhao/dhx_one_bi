#!/bin/bash

# build-docker.sh - Docker镜像构建脚本

# 设置默认值
IMAGE_NAME="sanofi-app"
TAG="latest"
DOCKERFILE_PATH="./Dockerfile"

# 构建Docker镜像
echo "Building Docker image: ${IMAGE_NAME}:${TAG}"
docker build -t ${IMAGE_NAME}:${TAG} .

# 检查构建是否成功
if [ $? -eq 0 ]; then
    echo "Docker image built successfully!"
    echo "Image: ${IMAGE_NAME}:${TAG}"

    # 显示构建的镜像
    docker images | grep ${IMAGE_NAME}
else
    echo "Failed to build Docker image!"
    exit 1
fi
