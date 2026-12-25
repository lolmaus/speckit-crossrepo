// Browser fixture for the local package sandbox. Restart after each refresh.
const { readFileSync } = require("node:fs");
const { createServer } = require("node:http");
const { join } = require("node:path");
const backend = require("./back/app.cjs");

// Load the two CommonJS modules from the frontend checkout in the browser.
const source = path => readFileSync(join(__dirname, "front", path), "utf8");
const page = `<!doctype html>
<meta charset="utf-8">
<title>Profile names</title>
<h1>Profile names</h1>
<form>
  <label>Name <input name="name"></label>
  <button>Show profile</button>
</form>
<p>Frontend <output id="front"></output></p>
<p>API <output id="back"></output></p>
<script>
  const contract = {};
  const frontend = {};
  (function (exports) {
    ${source("node_modules/@demo/contract/index.cjs")}
  })(contract);
  (function (exports, require) {
    ${source("app.cjs")}
  })(frontend, () => contract);

  document.querySelector("form").onsubmit = async event => {
    event.preventDefault();
    const name = new FormData(event.target).get("name");
    const response = await fetch("/profile?name=" + encodeURIComponent(name));
    const profile = await response.json();
    document.querySelector("#front").value = JSON.stringify(frontend.present(name));
    document.querySelector("#back").value = JSON.stringify(profile.label);
  };
</script>`;

const server = createServer((request, response) => {
  const url = new URL(request.url, "http://localhost");
  response.setHeader("Cache-Control", "no-store");
  if (url.pathname === "/profile") {
    response.setHeader("Content-Type", "application/json");
    response.end(JSON.stringify(backend.present(url.searchParams.get("name") ?? "")));
  } else if (url.pathname === "/") {
    response.setHeader("Content-Type", "text/html; charset=utf-8");
    response.end(page);
  } else {
    response.writeHead(404).end();
  }
});
server.listen(0, "127.0.0.1", () => {
  console.log("http://127.0.0.1:" + server.address().port);
});
