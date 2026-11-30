{ lib, pkgs, ... }:
let
  typedGraphCli = pkgs.stdenvNoCC.mkDerivation (finalAttrs: {
    pname = "typedgraph-cli";
    version = "0.31.0";

    src = pkgs.fetchurl {
      url = "https://registry.npmjs.org/@typedgraph/cli/-/cli-${finalAttrs.version}.tgz";
      hash = "sha512-n3FC5VO5o9lSFy/v2SGfNvs+xL1y1YqZzNLFMOVVLAqPMvbNMDr64Hj41xB4Mt3F48NkQTXslZB0qkKaEvKxKQ==";
    };

    nativeBuildInputs = [ pkgs.makeWrapper ];

    installPhase = ''
      runHook preInstall
      mkdir -p "$out/bin" "$out/lib/typedgraph-cli"
      cp -R . "$out/lib/typedgraph-cli"
      makeWrapper ${pkgs.nodejs_22}/bin/node "$out/bin/tg" \
        --add-flags "$out/lib/typedgraph-cli/dist/tg.mjs"
      runHook postInstall
    '';
  });

  canonPython = pkgs.python312.withPackages (pythonPackages: [ pythonPackages.pyyaml ]);
  canon = pkgs.writeShellScriptBin "canon" ''
    export PATH="${
      lib.makeBinPath [
        typedGraphCli
        pkgs.git
        pkgs.vale
      ]
    }:$PATH"
    exec ${canonPython}/bin/python3 ${./scripts}/canon.py "$@"
  '';
in
{
  home.packages = [
    (pkgs.writeShellScriptBin "obsidian-quick-note" (builtins.readFile ./scripts/obsidian-quick-note))
    typedGraphCli
    canon
  ];
}
