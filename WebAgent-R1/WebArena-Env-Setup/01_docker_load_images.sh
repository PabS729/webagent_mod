#!/bin/bash

# stop if any error occur
set -e

ARCHIVES_LOCATION="./images/"

source 00_vars.sh

assert() {
  if ! "$@"; then
    echo "Assertion failed: $@" >&2
    exit 1
  fi
}

# load_docker_image() {
#   local IMAGE_NAME="$1"
#   local INPUT_FILE="$2"

#   if ! docker images --format "{{.Repository}}:{{.Tag}}" | grep -q "^${IMAGE_NAME}:"; then
#     echo "Loading Docker image ${IMAGE_NAME} from ${INPUT_FILE}"
#     docker load --input "${INPUT_FILE}"
#   else
#     echo "Docker image ${IMAGE_NAME} is already loaded."
#   fi
# }
load_docker_image() {
  local IMAGE_NAME="$1"          # 例如  shopping_final_0712
  local INPUT_FILE="$2"          # 例如  ./images/shopping_final_0712.tar

  # 1. 等 daemon 就绪（最多 5 s）
  local n=0
  until docker version >/dev/null 2>&1; do
    ((n++<5)) || { echo "Docker daemon 仍未就绪，放弃"; return 1; }
    sleep 1
  done

  # 2. 精确匹配镜像全名（含 :tag 或默认 :latest）
  if docker images --format "{{.Repository}}:{{.Tag}}" | grep -Fxq "${IMAGE_NAME}"; then
    echo "Docker image ${IMAGE_NAME} 已存在，跳过加载."
    return 0
  fi

  # 3. 加载 + 简单重试
  echo "Loading Docker image ${IMAGE_NAME} from ${INPUT_FILE}"
  if ! sudo docker load --input "${INPUT_FILE}"; then
    echo "首次加载失败，再试一次..."
    sudo docker load --input "${INPUT_FILE}"
  fi
}

# make sure all required files are here
assert [ -f ${ARCHIVES_LOCATION}/shopping_final_0712.tar ]
assert [ -f ${ARCHIVES_LOCATION}/shopping_admin_final_0719.tar ]
assert [ -f ${ARCHIVES_LOCATION}/postmill-populated-exposed-withimg.tar ]
assert [ -f ${ARCHIVES_LOCATION}/gitlab-populated-final-port8023.tar ]
assert [ -f ${ARCHIVES_LOCATION}/openstreetmap-website-db.tar.gz ]
assert [ -f ${ARCHIVES_LOCATION}/openstreetmap-website-web.tar.gz ]
assert [ -f ${ARCHIVES_LOCATION}/openstreetmap-website.tar.gz ]
assert [ -f ${ARCHIVES_LOCATION}/wikipedia_en_all_maxi_2022-05.zim ]

# load docker images (if needed)
load_docker_image "shopping_final_0712" "${ARCHIVES_LOCATION}/shopping_final_0712.tar"
load_docker_image "shopping_admin_final_0719" ${ARCHIVES_LOCATION}/shopping_admin_final_0719.tar
load_docker_image "postmill-populated-exposed-withimg" "${ARCHIVES_LOCATION}/postmill-populated-exposed-withimg.tar"
load_docker_image "gitlab-populated-final-port8023" "${ARCHIVES_LOCATION}/gitlab-populated-final-port8023.tar"
load_docker_image "openstreetmap-website-db" "${ARCHIVES_LOCATION}/openstreetmap-website-db.tar.gz"
load_docker_image "openstreetmap-website-web" "${ARCHIVES_LOCATION}/openstreetmap-website-web.tar.gz"

# extract openstreetmap archive locally (if needed)
if [ ! -d ./openstreetmap-website ]; then
  echo "Extracting openstreemap archive..."
  tar -xzf ${ARCHIVES_LOCATION}/openstreetmap-website.tar.gz
else
  echo "Openstreemap archive already extracted."
fi

# copy wikipedia archive to local folder (if needed)
WIKIPEDIA_ARCHIVE=wikipedia_en_all_maxi_2022-05.zim
if [ ! -f ./wiki/${WIKIPEDIA_ARCHIVE} ]; then
  echo "Moving wikipedia archive..."
  mkdir -p ./wiki
  cp ${ARCHIVES_LOCATION}/${WIKIPEDIA_ARCHIVE} ./wiki
else
  echo "Wikipedia archive already present."
fi
