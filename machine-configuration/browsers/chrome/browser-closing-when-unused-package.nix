{ pkgs, browser }:
let
  executable = pkgs.lib.getExe browser;
  name = baseNameOf executable;
  python = pkgs.python312.withPackages (packages: [ packages.psutil ]);
  liveCheckoutPath = pkgs.liveCheckoutPath or (path: "${path}");
  launcher = pkgs.writeShellScript name ''
    for argument in "$@"; do
      case "$argument" in
      --headless | --headless=*)
        (${python}/bin/python3 ${liveCheckoutPath ./scripts/close_unused_headless_browser.py} \
          "$$" "$PPID" "$@" </dev/null >/dev/null 2>&1 &)
        break
        ;;
      esac
    done
    exec ${executable} "$@"
  '';
in
pkgs.symlinkJoin {
  name = "${name}-closing-when-unused";
  paths = [ browser ];
  postBuild = ''
    rm "$out/bin/${name}"
    ln -s ${launcher} "$out/bin/${name}"
  '';
  meta.mainProgram = name;
}
