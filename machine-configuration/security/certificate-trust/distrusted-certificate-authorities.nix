let
  nixCertificateBundle = [ ];
  appleCertificateBundle = [
    "emSign ECC Root CA - G3"
    "AAA Certificate Services"
  ];
in
{
  inherit nixCertificateBundle;
  inherit appleCertificateBundle;
}
