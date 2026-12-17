{ latest, ... }:
latest.buildGo127Module {
  pname = "herdrex";
  version = "0.1.0";

  src = latest.fetchFromGitHub {
    owner = "elonnzhang";
    repo = "Herdrex";
    rev = "285dd6fd615cb76c5940ac4c855352e09d5e1b6a";
    hash = "sha256-TYghrcwyYIDeVunB8opFn0xReePOUgdgqh9VtlK6noA=";
  };

  vendorHash = "sha256-H0felNxxv4ng4GQ3V28o+rJRdGUfc8m9O7LhePa3xe8=";

  subPackages = [ "cmd/herdrex" ];

  doCheck = false;

  meta = {
    description = "Serves a local herdr server as a Rex host";
    homepage = "https://github.com/elonnzhang/Herdrex";
    license = latest.lib.licenses.mit;
    mainProgram = "herdrex";
    platforms = latest.lib.platforms.linux ++ latest.lib.platforms.darwin;
  };
}
