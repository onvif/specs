const fs = require("node:fs/promises");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const SaxonJS = require("saxon-js");

const repositoryRoot = path.resolve(__dirname, "..");
const wsdlRoot = path.join(repositoryRoot, "wsdl");
const stylesheetSourceFileName = path.join(__dirname, "onvif-wsdl-viewer.xsl");
const stylesheetFileName = path.join(__dirname, "onvif-wsdl-viewer.sef.json");

async function findWsdlFiles(directory) {
  const entries = await fs.readdir(directory, { withFileTypes: true });
  const files = [];

  for (const entry of entries.sort((a, b) => a.name.localeCompare(b.name))) {
    const entryPath = path.join(directory, entry.name);
    if (entry.isDirectory()) {
      files.push(...(await findWsdlFiles(entryPath)));
    } else if (entry.isFile() && entry.name.endsWith(".wsdl")) {
      files.push(entryPath);
    }
  }

  return files;
}

function findExternalImports(document, baseUri) {
  const references = new Set();
  const result = SaxonJS.XPath.evaluate(
    "//*[local-name() = 'import' or local-name() = 'include']/(@location | @schemaLocation) ! string(.)",
    document,
  );
  const values = Array.isArray(result) ? result : [result];
  for (const value of values) {
    if (value === null || value === undefined) {
      continue;
    }

    const resolved = new URL(String(value), baseUri);
    if (resolved.protocol === "http:" || resolved.protocol === "https:") {
      references.add(resolved.href);
    }
  }
  return references;
}

async function createRemoteDocumentPool(wsdlFiles) {
  const xmlFiles = [
    ...wsdlFiles,
    ...(await findFilesByExtension(wsdlRoot, ".xsd")),
  ];
  const pending = new Set();
  for (const fileName of xmlFiles) {
    const document = await SaxonJS.getResource({ file: fileName, type: "xml" });
    for (const reference of findExternalImports(document, pathToFileURL(fileName))) {
      pending.add(reference);
    }
  }

  const documentPool = {};
  const processed = new Set();
  while (pending.size > 0) {
    const [uri] = pending;
    pending.delete(uri);
    if (processed.has(uri)) {
      continue;
    }
    processed.add(uri);

    const document = await SaxonJS.getResource({ location: uri, type: "xml" });
    documentPool[uri] = document;
    for (const reference of findExternalImports(document, uri)) {
      if (!processed.has(reference)) {
        pending.add(reference);
      }
    }
  }

  return documentPool;
}

async function findFilesByExtension(directory, extension) {
  const entries = await fs.readdir(directory, { withFileTypes: true });
  const files = [];

  for (const entry of entries.sort((a, b) => a.name.localeCompare(b.name))) {
    const entryPath = path.join(directory, entry.name);
    if (entry.isDirectory()) {
      files.push(...(await findFilesByExtension(entryPath, extension)));
    } else if (entry.isFile() && entry.name.endsWith(extension)) {
      files.push(entryPath);
    }
  }

  return files;
}

async function ensureOutputDoesNotExist(fileName) {
  try {
    await fs.access(fileName);
  } catch (error) {
    if (error.code === "ENOENT") {
      return;
    }
    throw error;
  }

  throw new Error(`Refusing to overwrite existing file: ${fileName}`);
}

async function main() {
  await Promise.all([
    fs.access(stylesheetSourceFileName),
    fs.access(stylesheetFileName),
  ]);

  const wsdlFiles = await findWsdlFiles(wsdlRoot);
  if (wsdlFiles.length === 0) {
    throw new Error(`No WSDL files found under ${wsdlRoot}`);
  }

  const documentPool = await createRemoteDocumentPool(wsdlFiles);
  const htmlFiles = [];
  for (const sourceFileName of wsdlFiles) {
    const outputFileName = sourceFileName.replace(/\.wsdl$/, ".html");
    await ensureOutputDoesNotExist(outputFileName);
    const result = await SaxonJS.transform(
      {
        stylesheetFileName,
        sourceFileName,
        destination: "serialized",
        documentPool,
      },
      "async",
    );
    if (typeof result.principalResult !== "string") {
      throw new Error(`SaxonJS returned no serialized result for ${sourceFileName}`);
    }
    await fs.writeFile(outputFileName, result.principalResult, "utf8");
    htmlFiles.push(path.relative(repositoryRoot, outputFileName).split(path.sep).join("/"));
  }

  if (process.env.GITHUB_OUTPUT) {
    const delimiter = `WSDL_HTML_FILES_${process.pid}`;
    await fs.appendFile(
      process.env.GITHUB_OUTPUT,
      `html_files<<${delimiter}\n${htmlFiles.join("\n")}\n${delimiter}\n`,
      "utf8",
    );
  }

  console.log(`Generated ${htmlFiles.length} WSDL HTML files.`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
