const OrganMatcher = artifacts.require("OrganMatcher");

module.exports = function (deployer) {
  deployer.deploy(OrganMatcher);
};
