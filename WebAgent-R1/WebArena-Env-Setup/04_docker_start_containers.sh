#!/bin/bash

# stop if any error occur
set -e

docker start gitlab
docker start shopping
docker start shopping_admin
docker start forum
# docker start kiwix33
docker start wikipedia

cd openstreetmap-website/
docker compose start

echo -n -e "Waiting 60 seconds for all services to start..."
sleep 60
echo -n -e " done\n"

set +e   # 关闭快速失败
cd ..
source 00_vars.sh
sleep 5
for p in $SHOPPING_PORT $SHOPPING_ADMIN_PORT $REDDIT_PORT $GITLAB_PORT $WIKIPEDIA_PORT $MAP_PORT; do
  echo -n "port $p  "
  curl -s -o /dev/null -w "%{http_code}\n" http://localhost:$p || echo "DOWN"
done

