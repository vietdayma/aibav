/**
 * setupProxy.js — CRA Dev Proxy
 * Forward /api/v1/* → http://localhost:8000/api/v1/*
 * Tránh lỗi allowedHosts khi dùng "proxy" trong package.json với react-scripts 5.x
 */
const { createProxyMiddleware } = require("http-proxy-middleware");

module.exports = function (app) {
  app.use(
    "/api/v1",
    createProxyMiddleware({
      target: "http://localhost:8000",
      changeOrigin: true,
      logLevel: "warn",
    })
  );
};
