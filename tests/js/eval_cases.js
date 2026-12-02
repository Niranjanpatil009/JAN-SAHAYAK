// Reads [{rule, values}] from stdin, prints [bool,...] using the BROWSER implementation (static/js/rules.js).
const { evaluate } = require("../../static/js/rules.js");
let s = ""; process.stdin.on("data", d => s += d).on("end", () => console.log(JSON.stringify(JSON.parse(s).map(c => evaluate(c.rule, c.values)))));
