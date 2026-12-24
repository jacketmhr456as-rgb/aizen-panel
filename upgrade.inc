proxy_http_version 1.1;
proxy_set_header Upgrade $http_upgrade;
proxy_set_header Connection $conn_up;
proxy_set_header Host $host;
# browser-like request context for realtime upgrades (a real web app sends these)
proxy_set_header Accept-Language $http_accept_language;
proxy_set_header Origin $http_origin;
proxy_connect_timeout 5s;
proxy_read_timeout 1d;
proxy_send_timeout 1d;
proxy_socket_keepalive on;
# hide backend identity on upgraded connections
proxy_hide_header X-Powered-By;
proxy_hide_header X-Backend-Server;
proxy_intercept_errors on;      # a bad request on a config path gets the website's own error page
proxy_buffering off;
proxy_request_buffering off;
access_log off;              # no disk write per connection = less delay
