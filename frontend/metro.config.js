const { getDefaultConfig } = require('expo/metro-config');

/** @type {import('expo/metro-config').MetroConfig} */
const config = getDefaultConfig(__dirname);

// Prevent Metro from calling readlink() on Windows OneDrive cloud reparse points / .bin shims
config.resolver.unstable_enableSymlinks = false;

module.exports = config;
