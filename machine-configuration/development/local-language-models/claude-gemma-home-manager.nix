{
  config,
  isDarwin,
  lib,
  pkgs,
  ...
}:
let
  onDemandService =
    import
      ../../../agent-harness/harnesses/claude-code/model-providers/api-translation/on-demand-service
      {
        inherit pkgs;
      };
  serviceLabel = "com.dotfiles.claude-gemma";
  listenAddress = "127.0.0.1";
  listenPort = "8044";
  baseUrl = "http://${listenAddress}:${listenPort}";
  modelId = "gemma4";
  model = pkgs.fetchurl {
    url = "https://huggingface.co/OS-Software/gemma-4-26B-A4B-it-qat-q4_0-uncensored-heretic-v2-GGUF/resolve/754b6d40a6505ca990a3f42bc013b1aabdc88ac1/gemma-4-26B-A4B-it-qat-q4_0-uncensored-heretic-v2-Q4_0.gguf";
    sha256 = "b838ac279cbdee56ae9da9df8aab9d34792a1e96dbbb07967f1b46be031e1d50";
  };
  inferenceArchive = pkgs.fetchurl {
    url = "https://github.com/ggml-org/llama.cpp/releases/download/b12977/llama-b12977-bin-macos-arm64.tar.gz";
    sha256 = "3eca6041c3a4e1a42c56136c34b88c55f5dc52028b8947f3e688548de1d7b1c9";
  };
  inferencePackage = pkgs.runCommand "llama-cpp-metal-b12977" { } ''
    mkdir -p "$out/bin"
    tar -xzf ${inferenceArchive} -C "$out/bin" --strip-components=1
  '';
  readyClaude = pkgs.writeShellScript "claude-gemma-session" ''
    set -euo pipefail
    ${lib.getExe pkgs.curl} --fail --silent --show-error --retry 60 --retry-connrefused --retry-delay 1 --retry-max-time 60 --max-time 3 ${baseUrl}/v1/models |
      ${lib.getExe pkgs.jq} -e --arg model ${modelId} '.data | any(.id == $model)' >/dev/null
    exec ${config.claude.package}/bin/claude --model ${modelId} --name "Claude Gemma 4" --strict-mcp-config --tools "Bash,Read,Edit,Write,Grep,Glob" "$@"
  '';
  lifecycleArguments = onDemandService.lifecycleProgramArguments ++ [
    "--registry-directory"
    "${config.xdg.stateHome}/claude-gemma/launchers"
    "--listen-address"
    listenAddress
    "--listen-port"
    listenPort
    "--service-controller"
    onDemandService.serviceControllerName
    "--service-label"
    serviceLabel
    "--startup-timeout-seconds"
    "20"
    "--unavailable-message"
    "Gemma did not open its local port. Check ~/Library/Logs/claude-gemma.log."
    "--"
    "${readyClaude}"
  ];
in
{
  config = lib.mkIf isDarwin {
    home.packages = [
      (pkgs.writeShellApplication {
        name = "claude-gemma";
        runtimeEnv = {
          ANTHROPIC_BASE_URL = baseUrl;
          ANTHROPIC_AUTH_TOKEN = "gemma4-local-loopback";
          ANTHROPIC_DEFAULT_FABLE_MODEL = modelId;
          ANTHROPIC_DEFAULT_OPUS_MODEL = modelId;
          ANTHROPIC_DEFAULT_SONNET_MODEL = modelId;
          ANTHROPIC_DEFAULT_HAIKU_MODEL = modelId;
          CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC = "1";
          CLAUDE_CODE_MAX_OUTPUT_TOKENS = "1536";
          NO_PROXY = "${listenAddress},localhost";
        };
        text = ''
          unset ANTHROPIC_API_KEY CLAUDE_CODE_USE_BEDROCK CLAUDE_CODE_USE_VERTEX CLAUDE_CODE_USE_FOUNDRY
          exec ${lib.escapeShellArgs lifecycleArguments} "$@"
        '';
      })
    ];

    launchd.agents.claude-gemma = {
      enable = true;
      config = {
        Label = serviceLabel;
        RunAtLoad = false;
        KeepAlive = false;
        StandardOutPath = "${config.home.homeDirectory}/Library/Logs/claude-gemma.log";
        StandardErrorPath = "${config.home.homeDirectory}/Library/Logs/claude-gemma.log";
        ProgramArguments = [
          "${inferencePackage}/bin/llama-server"
          "--model"
          "${model}"
          "--alias"
          modelId
          "--host"
          listenAddress
          "--port"
          listenPort
          "--ctx-size"
          "32768"
          "--parallel"
          "1"
          "--gpu-layers"
          "99"
          "--flash-attn"
          "on"
          "--cache-type-k"
          "q8_0"
          "--cache-type-v"
          "q8_0"
          "--ubatch-size"
          "256"
          "--cors-origins"
          "localhost"
          "--offline"
          "--no-ui-mcp-proxy"
          "--cache-ram"
          "0"
          "--sleep-idle-seconds"
          "600"
        ];
      };
    };
  };
}
