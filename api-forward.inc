proxy_http_version 1.1;
proxy_set_header Host $host;
proxy_set_header Connection "";
proxy_set_header X-Forwarded-Proto https;
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
# browser-like request context forwarded to the panel (a real web app sends these)
proxy_set_header Accept-Language $http_accept_language;
proxy_set_header Accept $http_accept;
proxy_request_buffering on;
proxy_buffering on;
client_max_body_size 1m;
proxy_connect_timeout 2s;
proxy_read_timeout 70s;
# hide backend identity — the panel should not advertise its stack
proxy_hide_header X-Powered-By;
proxy_hide_header X-Backend-Server;
# realistic API response headers, like any modern web app
add_header X-Content-Type-Options "nosniff" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Cache-Control "no-store" always;
# real visitor ip for the login lock (these always overwrite whatever the browser sent)
proxy_set_header X-Aizen-Remote $remote_addr;
proxy_set_header X-Aizen-Real $http_x_real_ip;
proxy_set_header X-Aizen-XFF $http_x_forwarded_for;
