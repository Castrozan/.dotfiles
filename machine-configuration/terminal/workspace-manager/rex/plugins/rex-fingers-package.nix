{ unstable }:
unstable.buildGo127Module {
  pname = "rex-fingers";
  version = "0.8.2";

  src = unstable.fetchFromGitHub {
    owner = "xeind";
    repo = "rex-fingers";
    rev = "b1d2570b5b2dc796b5652e9747647c98076927c0";
    hash = "sha256-caa5LSeym9SU7IpUhklmg9xw4IZ9Zmv2X2CBc3y4H/U=";
  };

  vendorHash = "sha256-UOIehihuKwGSGWnvMIqVUIQ4MJLRGvmKs9fpfwGXFp8=";

  subPackages = [ "." ];
  env.CGO_ENABLED = 0;
  doCheck = false;

  postInstall = ''
    install -Dm444 lua/rex-fingers/init.lua $out/share/rex-fingers/init.lua
  '';

  meta.mainProgram = "rex-fingers";
}
