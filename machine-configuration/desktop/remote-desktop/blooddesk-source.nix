{ pkgs }:
{
  version = "3.4.11";
  src = pkgs.fetchFromGitHub {
    owner = "Dafenxz0";
    repo = "blooddesk";
    rev = "a27f9e283a6e15d2adc6ba7224e70601500ce144";
    hash = "sha256-XoTbe1MDvxOmB9mk1+GPK8FA3pLWoSTMru3waDAgZ+s=";
  };
}
