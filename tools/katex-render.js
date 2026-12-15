// Renders math to HTML at build time, so pages need no KaTeX JavaScript.
// stdin: JSON [[tex, displayMode], ...]  stdout: JSON [html, ...]
const katex = require("../site/assets/katex/katex.min.js");
let input = "";
process.stdin.on("data", (d) => (input += d));
process.stdin.on("end", () => {
  const out = JSON.parse(input).map(([tex, display]) =>
    katex.renderToString(tex, { displayMode: display, throwOnError: false })
  );
  process.stdout.write(JSON.stringify(out));
});
