import api from '@neteasecloudmusicapienhanced/api';

const serve = api.serveNcmApi || api.default?.serveNcmApi;
const host = process.env.NCM_HOST || '127.0.0.1';
const port = Number(process.env.NCM_PORT || 3000);
if (typeof serve !== 'function' || !Number.isInteger(port) || port < 1 || port > 65535) {
  console.error('Invalid NCM API export or port.');
  process.exit(1);
}

let app;
let stopping = false;
function shutdown() {
  if (stopping) return;
  stopping = true;
  const timer = setTimeout(() => process.exit(0), 2000);
  timer.unref();
  if (app?.server) {
    app.server.close(() => process.exit(0));
    app.server.closeIdleConnections?.();
  } else {
    process.exit(0);
  }
}
process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
try {
  app = await serve({ port, host, checkVersion: false });
} catch {
  console.error('NCM API failed to start. Check installation and port availability.');
  process.exit(1);
}
