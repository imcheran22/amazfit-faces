// Builds one face as a Zepp "preview" package, the kind the Zepp app's Developer Mode scanner installs.
// A plain `zeus build` makes a store-upload ("production") package instead, which the watch does not accept from a scan.
// Run inside a face folder: node ../tools/preview_build.js <folder holding node_modules/@zeppos/zeus-cli>
// The package carries a 48-hour install window, so rebuild before scanning again after that.
const path = require('path');
const utils = require(path.join(process.argv[2], 'node_modules/@zeppos/zeus-cli/private-modules/zeppos-app-utils/dist/index.js'));
const app = require(path.resolve('app.json'));
utils.modules
  .buildSupportV3Config(path.resolve('./'), 'preview', { _: ['preview'], target: 'gtr-3', renameWithAppId: app.app.appId })
  .then((name) => { console.log('built', name); process.exit(0); })
  .catch((e) => { console.error(e); process.exit(1); });
