limit_except GET HEAD { deny all; }
proxy_pass http://web:8000;
proxy_set_header Host localhost;
proxy_set_header X-Forwarded-Proto http;
proxy_set_header Cookie "";
proxy_hide_header Set-Cookie;
