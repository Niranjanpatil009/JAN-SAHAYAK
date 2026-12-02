/* Browser twin of spec.evaluate() in apps/profiles/spec.py. A test runs both on thousands of cases and demands identical answers. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(); else root.JSRules = factory();
})(this, function () {
  function evaluate(rule, v) {
    if (!rule) return true;
    if (rule.all) return rule.all.every(function (r) { return evaluate(r, v); });
    if (rule.any) return rule.any.some(function (r) { return evaluate(r, v); });
    var x = v[rule.f]; x = (x === undefined || x === null) ? "" : String(x);
    if (rule.op === "eq") return x === rule.v;
    if (rule.op === "ne") return x !== rule.v;
    if (rule.op === "in") return rule.v.indexOf(x) !== -1;
    return false;
  }
  return { evaluate: evaluate };
});
