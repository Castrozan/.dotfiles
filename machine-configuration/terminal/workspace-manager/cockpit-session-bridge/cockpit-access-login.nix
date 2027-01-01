{ pkgs }:
{
  pythonWithLoginCheck = pkgs.python3.withPackages (pythonPackages: [
    pythonPackages.websockets
    pythonPackages.pyjwt
    pythonPackages.cryptography
  ]);

  environment = {
    COCKPIT_SESSION_BRIDGE_ACCESS_ISSUER = "https://lucaszanoni.cloudflareaccess.com";
    COCKPIT_SESSION_BRIDGE_ACCESS_AUDIENCE = "11416175679bfadf012698d631d86791b335b8c94242e6a39fdbe9594f10bccf";
    COCKPIT_SESSION_BRIDGE_ACCESS_OWNER_EMAIL = "castro.lucas290@gmail.com";
    SSL_CERT_FILE = "${pkgs.cacert}/etc/ssl/certs/ca-bundle.crt";
  };
}
