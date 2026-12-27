import fs from "node:fs";
import path from "node:path";
import { Config } from "@remotion/cli/config";

Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
Config.setConcurrency(2);
Config.setCrf(22);
// Keep the only dependency/cache tree at the workspace root.
Config.overrideWebpackConfig((config) => ({
  ...config,
  cache: typeof config.cache === "object" && config.cache
    ? { ...config.cache, cacheDirectory: path.resolve(fs.existsSync("server.js") ? "." : "..", "node_modules/.cache/webpack") }
    : config.cache,
}));

const systemChrome = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
if (fs.existsSync(systemChrome)) {
  Config.setBrowserExecutable(systemChrome);
}
