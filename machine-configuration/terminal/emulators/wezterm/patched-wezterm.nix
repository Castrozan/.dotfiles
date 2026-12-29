{ latest }:
latest.wezterm.overrideAttrs (
  previousAttributes:
  {
    patches = (previousAttributes.patches or [ ]) ++ [
      ./wezterm-patches/hide-quick-select-help-row.patch
    ];
  }
  // latest.lib.optionalAttrs latest.stdenv.hostPlatform.isDarwin {
    env = (previousAttributes.env or { }) // {
      NIX_CFLAGS_COMPILE = toString [
        (previousAttributes.env.NIX_CFLAGS_COMPILE or "")
        "-Wno-error=incompatible-pointer-types"
      ];
    };
  }
)
