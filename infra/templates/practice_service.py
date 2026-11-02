"""Upstream engine diagnostic only; this is not an event challenge."""
import runpy
import socketserver

example = runpy.run_path('/opt/faust/examples/checker/example_service.py')


class Handler(example['RequestHandler']):
    def setup(self):
        super().setup()
        self.request.settimeout(5)


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 32


with Server(('0.0.0.0', 9999), Handler) as server:
    server.serve_forever()
