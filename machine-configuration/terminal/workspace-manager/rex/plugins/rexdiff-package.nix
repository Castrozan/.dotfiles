{ unstable }:
unstable.buildGo127Module {
  pname = "rexdiff";
  version = "0.7.0";

  src = unstable.fetchFromGitHub {
    owner = "rednafi";
    repo = "rexdiff";
    rev = "b74ab91e9063e868c207d0535dff02ccd67ed1e6";
    hash = "sha256-AjYze24Us6vw3RQhB83UevP3W1hBGfECxCM2IfyQWtI=";
  };

  vendorHash = "sha256-cuONUZGA6fuR+JRMeOgj280Zamg08JQP8yB2mEIoYgs=";

  subPackages = [ "cmd/rexdiff" ];
  env.CGO_ENABLED = 0;
  doCheck = false;

  postInstall = ''
    mkdir -p $out/share/rexdiff
    {
      echo "local BIN = \"$out/bin/rexdiff\""
      cat cmd/rexdiff/rexdiff_toggle.lua
    } > $out/share/rexdiff/rexdiff_toggle.lua
  '';

  meta.mainProgram = "rexdiff";
}
