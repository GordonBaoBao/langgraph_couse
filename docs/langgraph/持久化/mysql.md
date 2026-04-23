
1:安装mysql
docker run -d --name mysql -p 3306:3306 -e MYSQL_ROOT_PASSWORD=123456 -v mysql_data:/var/lib/mysql --restart=always mysql:8.0

2:安装依赖
pip install pymysql dbutils