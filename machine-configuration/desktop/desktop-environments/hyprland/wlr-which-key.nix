{ pkgs, ... }:
let
  wlrWhichKeyThemed = pkgs.writeShellScriptBin "wlr-which-key-themed" ''
    THEME_STYLE="$HOME/.config/hypr-theme/current/theme/wlr-which-key-style.yaml"
    COMPOSED_CONFIG="$XDG_RUNTIME_DIR/wlr-which-key.yaml"
    [[ -f "$THEME_STYLE" ]] || THEME_STYLE=/dev/null
    cat "$THEME_STYLE" ${pkgs.liveCheckoutPath ./program-configuration/wlr-which-key-menu.yaml} > "$COMPOSED_CONFIG"
    exec ${pkgs.wlr-which-key}/bin/wlr-which-key "$COMPOSED_CONFIG"
  '';
in
{
  home.packages = [
    pkgs.wlr-which-key
    wlrWhichKeyThemed
  ];
}
