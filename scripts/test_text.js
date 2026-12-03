// 单元测试：util.text() 对 LLM 各种返回结构的归一化（防 [object Object]）
// 用法：先在 frontend/ 执行 npx tsc src/util.ts --outDir ../scripts/.utiltest --module commonjs --target es2020 --skipLibCheck
//      再执行 node scripts/test_text.js
const path = require("path");
const { text } = require(path.join(__dirname, ".utiltest", "util.js"));

const cases = [
  ["纯字符串", "abc", "abc"],
  ["对象-疑点+应对", { flag: "空窗期半年", advice: "准备学习经历说法" }, "空窗期半年　应对：准备学习经历说法"],
  ["对象-风险键", { risk: "跳槽频繁" }, "跳槽频繁"],
  ["对象-未知键", { a: "x", b: "y" }, "x；y"],
  ["数组嵌套", ["p", { point: "q" }], "p；q"],
  ["null", null, ""],
  ["数字", 42, "42"],
];

let fail = 0;
for (const [name, input, want] of cases) {
  const got = text(input);
  const ok = got === want;
  if (!ok) fail++;
  console.log((ok ? "PASS " : "FAIL ") + name + " => " + JSON.stringify(got));
}
console.log(fail === 0 ? "TEXT_ALL_OK" : "TEXT_FAIL:" + fail);
process.exit(fail === 0 ? 0 : 1);
