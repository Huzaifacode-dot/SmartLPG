import urllib.parse

class VercelPathMiddleware:
    def __init__(self, wsgi_app):
        self.wsgi_app = wsgi_app

    def __call__(self, environ, start_response):
        qs = environ.get('QUERY_STRING', '')
        path_override = None

        # 1. Check __vercel_path from query string
        if '__vercel_path=' in qs:
            params = urllib.parse.parse_qs(qs, keep_blank_values=True)
            if '__vercel_path' in params:
                val = params.pop('__vercel_path')[0]
                if val and val != '/':
                    path_override = '/' + val.lstrip('/')
                else:
                    path_override = '/'
                clean_pairs = []
                for k, vals in params.items():
                    for v in vals:
                        clean_pairs.append(f"{urllib.parse.quote(k)}={urllib.parse.quote(v)}")
                environ['QUERY_STRING'] = '&'.join(clean_pairs)

        # 2. Check x-now-route-matches
        if not path_override and 'HTTP_X_NOW_ROUTE_MATCHES' in environ:
            try:
                matches = urllib.parse.parse_qs(environ['HTTP_X_NOW_ROUTE_MATCHES'])
                matched_val = matches.get('path', [None])[0] or matches.get('1', [None])[0]
                if matched_val:
                    path_override = '/' + matched_val.lstrip('/')
            except Exception:
                pass

        # 3. Check standard forwarded path headers
        if not path_override:
            header_cand = (
                environ.get('HTTP_X_FORWARDED_PATH')
                or environ.get('HTTP_X_FORWARDED_URI')
                or environ.get('HTTP_X_VERCEL_FORWARDED_FOR')
                or environ.get('HTTP_X_MATCHED_PATH')
                or environ.get('HTTP_X_VERCEL_MATCHED_PATH')
                or environ.get('REQUEST_URI')
            )
            if header_cand:
                cand_path = header_cand.split('?')[0]
                if cand_path and cand_path not in ('/api/index', '/api/index.py', '/api'):
                    path_override = cand_path

        # 4. Apply resolved path
        curr_p = environ.get('PATH_INFO', '')
        if path_override:
            environ['PATH_INFO'] = path_override
        elif curr_p in ('/api/index', '/api/index.py', '/api'):
            environ['PATH_INFO'] = '/'

        return self.wsgi_app(environ, start_response)

# Test cases
def dummy_app(environ, start_response):
    return environ['PATH_INFO'], environ['QUERY_STRING']

mw = VercelPathMiddleware(dummy_app)

test_cases = [
    # 1. Root route with /:path*
    ({'PATH_INFO': '/api/index', 'QUERY_STRING': '__vercel_path=/'}, ('/', '')),
    # 2. Root route with empty path
    ({'PATH_INFO': '/api/index', 'QUERY_STRING': '__vercel_path='}, ('/', '')),
    # 3. API route details-update
    ({'PATH_INFO': '/api/index', 'QUERY_STRING': '__vercel_path=/api/profile/details-update'}, ('/api/profile/details-update', '')),
    # 4. API route with extra query param
    ({'PATH_INFO': '/api/index', 'QUERY_STRING': '__vercel_path=/api/profile&user=42'}, ('/api/profile', 'user=42')),
    # 5. Route via HTTP_X_NOW_ROUTE_MATCHES
    ({'PATH_INFO': '/api/index', 'QUERY_STRING': '', 'HTTP_X_NOW_ROUTE_MATCHES': 'path=api%2Fpredict%2Fwhat-if'}, ('/api/predict/what-if', '')),
    # 6. Route with already correct PATH_INFO
    ({'PATH_INFO': '/api/profile/details-update', 'QUERY_STRING': ''}, ('/api/profile/details-update', '')),
]

all_passed = True
for i, (env, expected) in enumerate(test_cases):
    res = mw(env, None)
    if res == expected:
        print(f"Test {i+1} PASSED: {res}")
    else:
        print(f"Test {i+1} FAILED: expected {expected}, got {res}")
        all_passed = False

if all_passed:
    print("ALL 6 TESTS PASSED!")
