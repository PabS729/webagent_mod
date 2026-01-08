export GITLAB_PORT=9001
docker rm -f gitlab


docker create \
  --name gitlab \
  -p ${GITLAB_PORT}:${GITLAB_PORT} \
  -e GITLAB_PORT=${GITLAB_PORT} \
  -e GITLAB_OMNIBUS_CONFIG="
    external_url 'http://localhost:${GITLAB_PORT}';
    nginx['listen_port'] = ${GITLAB_PORT};
    nginx['listen_https'] = false;
  " \
  gitlab-populated-final-port8023 \
  /opt/gitlab/embedded/bin/runsvdir-start

docker start gitlab