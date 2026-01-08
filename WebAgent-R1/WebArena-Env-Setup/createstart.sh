source 00_vars.sh
# WebArena 五个容器
docker create --name shopping        -p "${SHOPPING_PORT}:80"       shopping_final_0712
docker create --name shopping_admin  -p "${SHOPPING_ADMIN_PORT}:80" shopping_admin_final_0719
docker create --name forum           -p "${REDDIT_PORT}:80"         postmill-populated-exposed-withimg
docker create --name gitlab          -p "${GITLAB_PORT}:80"         --env GITLAB_OMNIBUS_CONFIG="external_url 'http://localhost:${GITLAB_PORT}/'" gitlab-populated-final-port8023
docker create --name wikipedia       -p "${WIKIPEDIA_PORT}:80"      --volume="$(pwd)/wiki:/data" ghcr.io/kiwix/kiwix-serve:3.3.0 wikipedia_en_all_maxi_2022-05.zim
docker start shopping shopping_admin forum gitlab wikipedia

# openstreetmap 用 compose
cd openstreetmap-website/
docker compose up -d