{ homeDirectory }:
final: _previous:
let
  evaluatedRepositoryRoot = toString ../..;
  checkoutRoot = "${homeDirectory}/.dotfiles";
in
{
  liveCheckoutPath =
    repositoryPath:
    let
      evaluatedPath = toString repositoryPath;
    in
    if !(builtins.pathExists repositoryPath) then
      throw "liveCheckoutPath: ${evaluatedPath} does not exist"
    else if final.lib.hasPrefix "${evaluatedRepositoryRoot}/" evaluatedPath then
      checkoutRoot + final.lib.removePrefix evaluatedRepositoryRoot evaluatedPath
    else
      throw "liveCheckoutPath: ${evaluatedPath} is outside the dotfiles repository";
}
