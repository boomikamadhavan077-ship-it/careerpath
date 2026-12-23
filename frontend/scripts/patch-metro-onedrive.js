/**
 * Patches Metro's node crawler on Windows so OneDrive Files-On-Demand cloud
 * reparse points (which report isSymbolicLink() === true and fail readlink with EINVAL)
 * are treated as normal files/directories instead of crashing Expo Metro.
 */
const fs = require('fs');
const path = require('path');

const nodeModules = path.join(__dirname, '..', 'node_modules');

function patchExpoMetroCrawler(filePath) {
  if (!fs.existsSync(filePath)) return false;
  let src = fs.readFileSync(filePath, 'utf8');
  if (src.includes('ONEDRIVE_EINVAL_PATCH')) return false;

  const target =
    `                        const isDirectory = entry.isDirectory();\n` +
    `                        if (isDirectory && (name === '.git' || name === '.hg' || name === '.cxx')) {\n` +
    `                            continue;\n` +
    `                        }\n` +
    `                        const file = directory + _path().sep + name;\n` +
    `                        const isSymbolicLink = entry.isSymbolicLink();`;

  const replacement =
    `                        let isDirectory = entry.isDirectory();\n` +
    `                        if (isDirectory && (name === '.git' || name === '.hg' || name === '.cxx')) {\n` +
    `                            continue;\n` +
    `                        }\n` +
    `                        const file = directory + _path().sep + name;\n` +
    `                        let isSymbolicLink = entry.isSymbolicLink();\n` +
    `                        if (isSymbolicLink && process.platform === 'win32') { /* ONEDRIVE_EINVAL_PATCH */\n` +
    `                            try { _fs().readlinkSync(file); } catch (e) { if (e && e.code === 'EINVAL') { isSymbolicLink = false; try { isDirectory = _fs().statSync(file).isDirectory(); } catch {} } }\n` +
    `                        }`;

  const normalizedSrc = src.replace(/\r\n/g, '\n');
  if (!normalizedSrc.includes(target)) return false;
  src = normalizedSrc.replace(target, replacement);
  fs.writeFileSync(filePath, src, 'utf8');
  return true;
}

function patchMetroCrawler(filePath) {
  if (!fs.existsSync(filePath)) return false;
  let src = fs.readFileSync(filePath, 'utf8');
  if (src.includes('ONEDRIVE_EINVAL_PATCH')) return false;

  const normalizedSrc = src.replace(/\r\n/g, '\n');
  const target =
    `              const isSymbolicLink = entry.isSymbolicLink();\n` +
    `              if (ignore(file) || (!includeSymlinks && isSymbolicLink)) {\n` +
    `                continue;\n` +
    `              }\n` +
    `              const childNormal = !isWithinRoot\n` +
    `                ? pathUtils.absoluteToNormal(file)\n` +
    `                : dirNormal === ""\n` +
    `                  ? name\n` +
    `                  : dirNormal + path.sep + name;\n` +
    `              if (entry.isDirectory()) {`;

  const replacement =
    `              let isSymbolicLink = entry.isSymbolicLink();\n` +
    `              let isDirectory = entry.isDirectory();\n` +
    `              if (isSymbolicLink && process.platform === 'win32') { /* ONEDRIVE_EINVAL_PATCH */\n` +
    `                try { _nodeFs.default.readlinkSync(file); } catch (e) { if (e && e.code === 'EINVAL') { isSymbolicLink = false; try { isDirectory = _nodeFs.default.statSync(file).isDirectory(); } catch {} } }\n` +
    `              }\n` +
    `              if (ignore(file) || (!includeSymlinks && isSymbolicLink)) {\n` +
    `                continue;\n` +
    `              }\n` +
    `              const childNormal = !isWithinRoot\n` +
    `                ? pathUtils.absoluteToNormal(file)\n` +
    `                : dirNormal === ""\n` +
    `                  ? name\n` +
    `                  : dirNormal + path.sep + name;\n` +
    `              if (isDirectory) {`;

  if (!normalizedSrc.includes(target)) return false;
  src = normalizedSrc.replace(target, replacement);
  fs.writeFileSync(filePath, src, 'utf8');
  return true;
}

function patchExpoFileMapIndex(filePath) {
  if (!fs.existsSync(filePath)) return false;
  let src = fs.readFileSync(filePath, 'utf8').replace(/\r\n/g, '\n');
  if (src.includes("'EINVAL'")) return false;
  const target = `            if ([\n                'ENOENT',\n                'EACCESS'\n            ].includes(error.code ?? '')) {`;
  const replacement = `            if ([\n                'ENOENT',\n                'EACCESS',\n                'EINVAL'\n            ].includes(error.code ?? '')) {`;
  if (!src.includes(target)) return false;
  fs.writeFileSync(filePath, src.replace(target, replacement), 'utf8');
  return true;
}

const patched = [
  patchExpoMetroCrawler(path.join(nodeModules, '@expo', 'metro-file-map', 'build', 'crawlers', 'node', 'index.js')),
  patchExpoFileMapIndex(path.join(nodeModules, '@expo', 'metro-file-map', 'build', 'index.js')),
  patchMetroCrawler(path.join(nodeModules, 'metro-file-map', 'src', 'crawlers', 'node', 'index.js')),
  patchMetroCrawler(path.join(nodeModules, '@expo', 'metro', 'node_modules', 'metro-file-map', 'src', 'crawlers', 'node', 'index.js')),
].filter(Boolean).length;

console.log(`[patch-metro-onedrive] Checked Metro crawlers (${patched} patched).`);
