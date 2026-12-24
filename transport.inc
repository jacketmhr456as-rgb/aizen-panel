access_log off;
proxy_http_version 1.1;
proxy_set_header Host $host;
proxy_set_header Connection "";
proxy_buffering off;
proxy_request_buffering off;
proxy_socket_keepalive on;
# hide backend identity — a real web app does not advertise its stack
proxy_hide_header Server;
proxy_hide_header X-Powered-By;
proxy_hide_header X-Backend-Server;
proxy_hide_header X-Runtime;
# realistic response headers: realtime endpoints behave like a normal JSON API, not a raw proxy
add_header Cache-Control "no-store" always;
add_header X-Content-Type-Options "nosniff" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Content-Security-Policy "default-src 'self'" always;
proxy_intercept_errors on;      # a probe to this path gets the website's own 404 page, not the core's empty 404
client_max_body_size 0;
client_body_buffer_size 256k;
proxy_read_timeout 1d;
proxy_send_timeout 1d;
