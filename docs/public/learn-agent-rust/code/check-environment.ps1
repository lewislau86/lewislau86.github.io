# Run with: powershell -NoProfile -ExecutionPolicy Bypass -File .\check-environment.ps1 -Toolchain stable
# PowerShell counterpart of check-environment.sh for native Windows (Windows PowerShell 5.1 or PowerShell 7).
# Checks installed tools and a temporary Cargo project; installs nothing.
param(
  # Same as RUSTUP_TOOLCHAIN in the Bash script; leave empty to use the active toolchain.
  [string]$Toolchain = ''
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Native programs report failure through their exit code, not through PowerShell errors.
function Invoke-Checked([scriptblock]$Command) {
  # Let native stderr pass through as text in Windows PowerShell 5.1.
  $ErrorActionPreference = 'Continue'
  & $Command
  if ($LASTEXITCODE -ne 0) {
    throw "Command failed with exit code ${LASTEXITCODE}: $($Command.ToString().Trim())"
  }
}

foreach ($envCheckTool in 'rustup', 'rustc', 'cargo', 'git') {
  if (-not (Get-Command $envCheckTool -CommandType Application -ErrorAction SilentlyContinue)) {
    [Console]::Error.WriteLine("Missing command: $envCheckTool")
    exit 1
  }
}

# Restore the caller's environment even when the script is run inside an existing session.
$previousToolchain = $env:RUSTUP_TOOLCHAIN
$previousTargetDir = $env:CARGO_TARGET_DIR
try {
  if ($Toolchain) { $env:RUSTUP_TOOLCHAIN = $Toolchain }

  # region versions
  Invoke-Checked { rustup show active-toolchain }
  Invoke-Checked { rustc --version }
  Invoke-Checked { cargo --version }
  Invoke-Checked { cargo fmt --version }
  Invoke-Checked { cargo clippy --version }
  Invoke-Checked { git --version }
  # endregion versions

  # region smoke
  # Keep the check outside any existing Cargo workspace and remove it on exit.
  $envCheckDir = Join-Path ([IO.Path]::GetTempPath()) ('learn-agent-rust-env.' + [IO.Path]::GetRandomFileName())
  New-Item -ItemType Directory -Path $envCheckDir | Out-Null
  try {
    $env:CARGO_TARGET_DIR = Join-Path $envCheckDir 'target'

    $envCheckProject = Join-Path $envCheckDir 'agent-env-check'
    Invoke-Checked { cargo new --quiet --vcs none --edition 2024 $envCheckProject }
    $envCheckManifest = Join-Path $envCheckProject 'Cargo.toml'
    Invoke-Checked { cargo fmt --manifest-path $envCheckManifest --check }
    $envCheckOutput = (Invoke-Checked { cargo run --quiet --offline --manifest-path $envCheckManifest }) -join "`n"
    if ($envCheckOutput -cne 'Hello, world!') {
      throw "Unexpected program output: $envCheckOutput"
    }
    Write-Output $envCheckOutput
    Invoke-Checked { cargo clippy --quiet --offline --locked --manifest-path $envCheckManifest -- -D warnings }
    Write-Output 'Environment check passed: Rust + Cargo + rustfmt + Clippy.'
  }
  finally {
    Remove-Item -LiteralPath $envCheckDir -Recurse -Force -ErrorAction SilentlyContinue
  }
  # endregion smoke
}
finally {
  $env:RUSTUP_TOOLCHAIN = $previousToolchain
  $env:CARGO_TARGET_DIR = $previousTargetDir
}
