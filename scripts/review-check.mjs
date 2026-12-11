// Codex review helper: result validation (ajv) + retry-limit state. Needs the "ajv" package (exact version pinned by the installer).
// CLI:
//   node scripts/review-check.mjs schema-check <schema.json>
//   node scripts/review-check.mjs criteria-check <ticketId> <criteria.md>
//   node scripts/review-check.mjs validate <schema.json> <result.json> <ticketId> [criteria.md]
//   node scripts/review-check.mjs gate     <stateDir> <ticketId>          (exit 13 when limit reached)
//   node scripts/review-check.mjs record   <stateDir> <ticketId> <verdict>
//   node scripts/review-check.mjs show     <stateDir> <ticketId>
//   node scripts/review-check.mjs write-verdict <dir> <ticketId> <baseShaOrEMPTY> <headSha> <result.json> <criteriaPath> <criteriaCommit> <criteriaBlob>
// (There is deliberately no reset command; see scripts/review-reset.sh, user-only.)
import { readFileSync, writeFileSync, mkdirSync, existsSync, renameSync, realpathSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import process from "node:process";
import Ajv from "ajv";

export const MAX_FAILS = 2;
const VERDICT_NAMES = ["PASS", "PASS_WITH_FOLLOWUPS", "FAIL", "BLOCKED"];
export const EXIT = { OK: 0, FAIL: 10, BLOCKED: 11, INVALID: 12, LIMIT: 13 };

// Standard JSON Schema validation (ajv, exact version pinned in package.json). No home-grown validator.
const ajv = new Ajv({ strict: true, allErrors: true, allowUnionTypes: true });

/** Compile the schema (throws on a malformed schema, incl. nested types) and validate `value`. Returns error list. */
export function validateSchema(schema, value) {
  const validate = ajv.compile(schema);
  if (validate(value)) return [];
  return (validate.errors ?? []).map((e) => `${e.instancePath || "$"}: ${e.message}`);
}

/**
 * Verdict consistency rules (docs/verification/review-policy.md). Returns error list.
 * Pass-family verdicts need >=1 requirement and every requirement `met`.
 * Unverified because of an external condition -> BLOCKED; because of missing implementation/evidence -> FAIL.
 */
export function checkVerdictRules(result, ticketId) {
  const errors = [];
  if (result.ticket_id !== ticketId) errors.push(`ticket_id mismatch (${result.ticket_id} != ${ticketId})`);
  const reqs = result.requirements_checked;
  const blocking = result.findings.filter((f) => f.severity === "P0" || f.severity === "P1");
  const minor = result.findings.filter((f) => f.severity === "P2" || f.severity === "P3");
  const notMet = reqs.some((r) => r.status === "not_met");
  const notVerified = reqs.some((r) => r.status === "not_verified");
  const v = result.verdict;
  const passFamily = v === "PASS" || v === "PASS_WITH_FOLLOWUPS";
  if (passFamily) {
    if (reqs.length === 0) errors.push("pass verdict with empty requirements_checked");
    if (notMet) errors.push("pass verdict but a requirement is not_met");
    if (notVerified) errors.push("pass verdict but a requirement is not_verified");
  }
  if (blocking.length > 0 && v !== "FAIL") errors.push("P0/P1 present: only FAIL is allowed");
  if (v === "PASS" && result.findings.length > 0) errors.push("PASS requires zero findings");
  if (v === "PASS_WITH_FOLLOWUPS" && minor.length === 0) errors.push("PASS_WITH_FOLLOWUPS requires P2/P3 findings");
  if (v === "FAIL" && blocking.length === 0 && !notMet && !notVerified) {
    errors.push("FAIL without P0/P1, not_met or not_verified grounds");
  }
  return errors;
}

/**
 * Fixed criterion IDs: every criterion line is `- [<TICKET>-C<n>] text`. Returns { ids, errors }.
 * Duplicate IDs, foreign-ticket IDs, malformed IDs and an empty set are errors.
 */
export function parseCriteria(text, ticketId) {
  const errors = [];
  const ids = [];
  const esc = ticketId.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const valid = new RegExp(`^${esc}-C[0-9]+$`);
  for (const line of text.split("\n")) {
    const m = /^\s*[-*]\s+\[([^\]\s]+)\]\s+\S/.exec(line);
    if (!m) continue;
    const id = m[1];
    if (!valid.test(id)) { errors.push(`invalid or foreign criterion id: ${id}`); continue; }
    if (ids.includes(id)) errors.push(`duplicate criterion id in criteria file: ${id}`);
    else ids.push(id);
  }
  if (ids.length === 0 && errors.length === 0) errors.push(`criteria file has no [${ticketId}-C<n>] criterion lines`);
  return { ids, errors };
}

/** Result criterion IDs vs the criteria file. Unknown/duplicate always invalid; exact-set match required for pass family. */
export function checkCriteriaCoverage(result, ids) {
  const errors = [];
  const got = result.requirements_checked.map((r) => r.criterion_id);
  const seen = new Set();
  for (const g of got) {
    if (!ids.includes(g)) errors.push(`unknown criterion_id in result: ${g}`);
    if (seen.has(g)) errors.push(`duplicate criterion_id in result: ${g}`);
    seen.add(g);
  }
  if (result.verdict === "PASS" || result.verdict === "PASS_WITH_FOLLOWUPS") {
    for (const id of ids) if (!seen.has(id)) errors.push(`missing criterion_id in result: ${id}`);
  }
  return errors;
}

/** Cheap structural check so a corrupt/foreign schema stops the run BEFORE Codex is invoked. Returns error list. */
export function checkSchemaShape(schema) {
  const errors = [];
  if (!schema || typeof schema !== "object" || schema.type !== "object") return ["schema root must be an object schema"];
  for (const k of ["ticket_id", "verdict", "findings", "requirements_checked", "confidence"]) {
    if (!schema.properties?.[k]) errors.push(`schema lacks property ${k}`);
    if (!(schema.required ?? []).includes(k)) errors.push(`schema does not require ${k}`);
  }
  const verdicts = schema.properties?.verdict?.enum;
  for (const v of VERDICT_NAMES) if (!verdicts?.includes(v)) errors.push(`schema verdict enum lacks ${v}`);
  const item = schema.properties?.requirements_checked?.items;
  if (!item?.properties?.criterion_id || !(item.required ?? []).includes("criterion_id")) errors.push("schema requirements_checked items need criterion_id");
  if (schema.additionalProperties !== false) errors.push("schema root must set additionalProperties:false");
  return errors;
}

export function verdictExit(v) {
  return v === "FAIL" ? EXIT.FAIL : v === "BLOCKED" ? EXIT.BLOCKED : EXIT.OK;
}

const stateFile = (dir, id) => join(dir, `${id}.json`);
function writeAtomic(file, text) {
  const tmp = `${file}.${process.pid}.tmp`;
  writeFileSync(tmp, text);
  renameSync(tmp, file); // atomic replace on the same filesystem
}

export function readState(dir, id) {
  const f = stateFile(dir, id);
  return existsSync(f) ? JSON.parse(readFileSync(f, "utf8")) : { fail_count: 0 };
}
export function recordVerdict(dir, id, verdict) {
  mkdirSync(dir, { recursive: true });
  const s = readState(dir, id);
  if (verdict === "FAIL") s.fail_count += 1;
  else if (verdict === "PASS" || verdict === "PASS_WITH_FOLLOWUPS") s.fail_count = 0;
  writeAtomic(stateFile(dir, id), JSON.stringify(s) + "\n");
  return s;
}

function out(s) { process.stdout.write(s + "\n"); }

function main(argv) {
  const [cmd, a, b, c] = argv;
  if (cmd === "schema-check") {
    let schema;
    try {
      schema = JSON.parse(readFileSync(a, "utf8"));
    } catch {
      out("SCHEMA INVALID: not valid JSON");
      return 2;
    }
    const errs = [];
    try {
      ajv.compile(schema);
    } catch (e) {
      errs.push(`not a valid JSON Schema: ${e instanceof Error ? e.message : String(e)}`);
    }
    if (errs.length === 0) errs.push(...checkSchemaShape(schema));
    if (errs.length > 0) {
      out("SCHEMA INVALID: " + errs.join("; "));
      return 2;
    }
    return EXIT.OK;
  }
  if (cmd === "criteria-check") {
    const { ids, errors } = parseCriteria(readFileSync(b, "utf8"), a);
    if (errors.length > 0) {
      out("CRITERIA INVALID: " + errors.join("; "));
      return 2;
    }
    out(ids.join(" "));
    return EXIT.OK;
  }
  if (cmd === "validate") {
    let result;
    try {
      result = JSON.parse(readFileSync(b, "utf8"));
    } catch {
      out("INVALID: result is not valid JSON");
      return EXIT.INVALID;
    }
    const schema = JSON.parse(readFileSync(a, "utf8"));
    let errs;
    try {
      errs = validateSchema(schema, result);
    } catch (e) {
      out(`INVALID: schema cannot be compiled (${e instanceof Error ? e.message : String(e)})`);
      return EXIT.INVALID;
    }
    if (errs.length === 0) errs.push(...checkVerdictRules(result, c));
    if (errs.length === 0 && argv[4]) {
      const { ids, errors } = parseCriteria(readFileSync(argv[4], "utf8"), c);
      errs.push(...errors, ...(errors.length === 0 ? checkCriteriaCoverage(result, ids) : []));
    }
    if (errs.length > 0) {
      out("INVALID: " + errs.join("; "));
      return EXIT.INVALID;
    }
    out(`VERDICT: ${result.verdict}`);
    return verdictExit(result.verdict);
  }
  if (cmd === "gate") {
    const s = readState(a, b);
    if (s.fail_count >= MAX_FAILS) {
      out(`LIMIT: ${b} already has ${s.fail_count} FAIL results. No third automatic fix; report to the user.`);
      return EXIT.LIMIT;
    }
    return EXIT.OK;
  }
  if (cmd === "record") {
    out(JSON.stringify(recordVerdict(a, b, c)));
    return EXIT.OK;
  }
  if (cmd === "show") {
    out(String(readState(a, b).fail_count));
    return EXIT.OK;
  }
  if (cmd === "write-verdict") {
    const [dir, id, base, head, file, cPath, cCommit, cBlob] = [a, b, c, argv[4], argv[5], argv[6], argv[7], argv[8]];
    const res = JSON.parse(readFileSync(file, "utf8"));
    mkdirSync(dir, { recursive: true });
    const rec = {
      ticket_id: id,
      reviewed_base_sha: base,
      reviewed_head_sha: head,
      verdict: res.verdict,
      verified_at: new Date().toISOString(),
      summary: res.summary,
      criteria_path: cPath ?? null,
      criteria_commit: cCommit ?? null,
      criteria_blob_sha: cBlob ?? null,
    };
    writeAtomic(join(dir, `${id}.json`), JSON.stringify(rec, null, 2) + "\n");
    return EXIT.OK;
  }
  out("usage: review-check.mjs schema-check|criteria-check|validate|gate|record|show|write-verdict ...");
  return 2;
}

// Compare real paths: node resolves symlinks in import.meta.url but not in argv[1] (e.g. macOS /tmp -> /private/tmp).
// A plain string compare would silently skip main() and exit 0 (fail-open).
const isMain = (() => {
  try {
    return !!process.argv[1] && import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href;
  } catch {
    return false;
  }
})();
if (isMain) {
  process.exitCode = main(process.argv.slice(2));
}
