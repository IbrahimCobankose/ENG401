// ENG401 - password protected copy of the phase 4 page for GitHub Pages
//
// Usage :  python src/modal_page.py          (writes 4.Aşama/modal_page.html)
//          node src/encrypt_page.mjs         (asks for the password, writes docs/index.html)
// The password can also be given in the PAGE_PASSWORD environment variable; it is never written to a file.
//
// docs/index.html contains only a login form and the page encrypted with AES-256-GCM; the key is derived
// from the password with PBKDF2-SHA256 (600 000 iterations). The browser decrypts the page with the Web
// Crypto API after the correct password is entered, so the data cannot be read from the published file
// without the password. Only Node.js's built-in crypto module is used.
import { createCipheriv, pbkdf2Sync, randomBytes } from "node:crypto";
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import readline from "node:readline";

const PROJECT = join(dirname(fileURLToPath(import.meta.url)), "..");
const SOURCE = join(PROJECT, "4.Aşama", "modal_page.html");
const TARGET = join(PROJECT, "docs", "index.html");
const ITERATIONS = 600000;

function askHidden(question) {
  return new Promise(resolve => {
    const rl = readline.createInterface({ input: process.stdin, output: process.stdout, terminal: true });
    rl._writeToOutput = s => { if (s.includes(question)) rl.output.write(s); };   // do not echo the typed password
    rl.question(question, answer => { rl.close(); process.stdout.write("\n"); resolve(answer); });
  });
}

let password = process.env.PAGE_PASSWORD;
if (!password) {
  password = await askHidden("Şifre / password: ");
  if (password !== await askHidden("Şifre tekrar / repeat: ")) { console.error("Şifreler aynı değil."); process.exit(1); }
}
if (password.length < 10) { console.error("Şifre en az 10 karakter olmalı (kısa şifreler kolay kırılır)."); process.exit(1); }

const salt = randomBytes(16), iv = randomBytes(12);
const key = pbkdf2Sync(password, salt, ITERATIONS, 32, "sha256");
const cipher = createCipheriv("aes-256-gcm", key, iv);
const data = Buffer.concat([cipher.update(readFileSync(SOURCE)), cipher.final(), cipher.getAuthTag()]);   // Web Crypto: ciphertext || tag

const page = `<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>Rt345 Modal Analiz</title>
<style>
  :root { --bg: #f6f5f1; --panel: #fff; --ink: #1d1f22; --muted: #62676e; --line: #d9d7d0; --accent: #2f5bd3; --err: #d32f2f; }
  @media (prefers-color-scheme: dark) { :root { --bg: #15171a; --panel: #1e2125; --ink: #e8e6e1; --muted: #a0a6ae; --line: #33373d; --accent: #7c9cff; --err: #ff7b72; } }
  * { box-sizing: border-box; }
  body { margin: 0; min-height: 100vh; display: grid; place-items: center; background: var(--bg); color: var(--ink);
    font: 13px/1.45 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; padding: 16px; }
  form { width: min(360px, 100%); background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 22px; }
  h1 { font-size: 15px; margin: 0 0 4px; } p { margin: 0 0 16px; color: var(--muted); font-size: 12px; }
  label { display: block; font-size: 12px; color: var(--muted); margin-bottom: 4px; }
  input { width: 100%; font: inherit; padding: 8px 10px; border: 1px solid var(--line); border-radius: 6px; background: var(--panel); color: var(--ink); }
  input:focus { outline: 2px solid var(--accent); outline-offset: -1px; }
  button { margin-top: 12px; width: 100%; font: inherit; font-weight: 600; padding: 8px; border: 0; border-radius: 6px; background: var(--accent); color: #fff; cursor: pointer; }
  button:disabled { opacity: .6; cursor: default; }
  .err { color: var(--err); font-size: 12px; min-height: 18px; margin-top: 8px; }
</style>
</head>
<body>
<form id="f" autocomplete="off">
  <h1>Rt345 Köprüsü — Modal Analiz</h1>
  <p>Bu sayfa şifrelidir. / This page is password protected.</p>
  <label for="pw">Şifre / Password</label>
  <input id="pw" type="password" autofocus required>
  <button id="go">Giriş / Enter</button>
  <div class="err" id="err" role="alert"></div>
</form>
<script>
// everything in a function scope: the decrypted page is written into this same window, so global names
// declared here would remain visible to (and clash with) the page's own scripts
(() => {
const SALT = "${salt.toString("base64")}", IV = "${iv.toString("base64")}", ITER = ${ITERATIONS};
const CIPHER = "${data.toString("base64")}";
const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
async function open(pw) {
  const base = await crypto.subtle.importKey("raw", new TextEncoder().encode(pw), "PBKDF2", false, ["deriveKey"]);
  const key = await crypto.subtle.deriveKey({ name: "PBKDF2", salt: b64(SALT), iterations: ITER, hash: "SHA-256" },
    base, { name: "AES-GCM", length: 256 }, false, ["decrypt"]);
  const html = new TextDecoder().decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: b64(IV) }, key, b64(CIPHER)));
  try { sessionStorage.setItem("rt345-pw", pw); } catch (_) {}   // this tab only: no new login after a reload
  document.open(); document.write(html); document.close();
}
document.getElementById("f").onsubmit = async e => {
  e.preventDefault();
  const btn = document.getElementById("go"), err = document.getElementById("err");
  btn.disabled = true; err.textContent = "";
  if (!window.crypto || !crypto.subtle) {   // Web Crypto exists only on https:// or localhost
    err.textContent = "Bu sayfa yalnızca https:// üzerinden açılabilir. / This page only works over https://.";
    btn.disabled = false; return;
  }
  try { await open(document.getElementById("pw").value); }
  catch (_) { err.textContent = "Şifre yanlış. / Wrong password."; btn.disabled = false; }
};
try { const pw = sessionStorage.getItem("rt345-pw"); if (pw) open(pw).catch(() => sessionStorage.removeItem("rt345-pw")); } catch (_) {}
})();
</script>
</body>
</html>
`;
mkdirSync(dirname(TARGET), { recursive: true });
writeFileSync(TARGET, page);
console.log(`docs/index.html written (${(page.length / 1024).toFixed(0)} KB, encrypted)`);
