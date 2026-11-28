{
  commandLineSwitches = [
    "--enable-gpu-rasterization"
    "--enable-quic"
    "--enable-zero-copy"
    "--ignore-gpu-blocklist"
    "--enable-smooth-scrolling"
    "--top-chrome-touch-ui=disabled"
  ];

  enabledFeatures = [
    "OverlayScrollbar"
    "ParallelDownloading"
    "WebContentsForceDark"
  ];
}
