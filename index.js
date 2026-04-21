import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const scriptPath = path.join(__dirname, "scripts", "yandex_mail.py");

function normalizeFlag(name) {
  return `--${String(name).replace(/[A-Z]/g, (char) => `-${char.toLowerCase()}`)}`;
}

function appendOptionArgs(args, key, value) {
  const flag = normalizeFlag(key);
  if (value === undefined || value === null || value === false) {
    return;
  }
  if (value === true) {
    args.push(flag);
    return;
  }
  if (Array.isArray(value)) {
    if (value.length === 0) {
      return;
    }
    args.push(flag, ...value.map((item) => String(item)));
    return;
  }
  args.push(flag, String(value));
}

function buildCliArgs(input) {
  if (Array.isArray(input?.args) && input.args.length > 0) {
    return input.args.map((item) => String(item));
  }

  if (typeof input?.command !== "string" || input.command.trim() === "") {
    return [];
  }

  const args = [input.command.trim()];
  const options = input.options && typeof input.options === "object" ? input.options : {};

  for (const [key, value] of Object.entries(options)) {
    appendOptionArgs(args, key, value);
  }

  return args;
}

function runPython(command, args, options = {}) {
  return spawnSync(command, args, {
    cwd: __dirname,
    encoding: "utf8",
    env: process.env,
    ...options,
  });
}

function runScript(cliArgs) {
  const attempts = process.platform === "win32"
    ? [
        ["py", ["-3", scriptPath, ...cliArgs]],
        ["python", [scriptPath, ...cliArgs]],
      ]
    : [
        ["python3", [scriptPath, ...cliArgs]],
        ["python", [scriptPath, ...cliArgs]],
      ];

  let lastResult = null;
  for (const [command, args] of attempts) {
    const result = runPython(command, args);
    if (!result.error || result.error.code !== "ENOENT") {
      return { command, args, result };
    }
    lastResult = { command, args, result };
  }
  return lastResult;
}

export default async function yandex_mail(input = {}) {
  const cliArgs = buildCliArgs(input);
  if (cliArgs.length === 0) {
    return {
      ok: false,
      message:
        "Provide either input.args as a CLI array or input.command with input.options.",
      example: {
        command: "list",
        options: { folder: "INBOX", limit: 10, unseen: true },
      },
    };
  }

  const execution = runScript(cliArgs);
  if (!execution) {
    return {
      ok: false,
      message: "Failed to initialize Python execution.",
    };
  }

  const { command, args, result } = execution;

  if (result.error) {
    return {
      ok: false,
      message: `Failed to run ${command}: ${result.error.message}`,
      command,
      args,
    };
  }

  return {
    ok: result.status === 0,
    status: result.status,
    signal: result.signal,
    stdout: result.stdout?.trim() ?? "",
    stderr: result.stderr?.trim() ?? "",
    command,
    args,
  };
}
