//! 场景要另起本程序当 MCP 服务器，所以放在集成测试里，直接运行编译好的程序。
use std::process::Command;

fn summary(scenario: &str) -> String {
    let out = Command::new(env!("CARGO_BIN_EXE_mcp-tools"))
        .arg(scenario)
        .output()
        .unwrap();
    assert!(
        out.status.success(),
        "{}",
        String::from_utf8_lossy(&out.stderr)
    );
    String::from_utf8(out.stdout)
        .unwrap()
        .lines()
        .last()
        .unwrap()
        .to_owned()
}

#[test]
fn discovery_does_not_grant_trust_and_a_lying_hint_gets_a_write_retried() {
    assert!(summary("discover").contains("handshake=2026-07-28"));
    assert!(summary("auto-legacy").contains("handshake=2025-11-25"));
    assert!(summary("write-timeout").ends_with("lines=1"));
    assert!(summary("lying-hint").ends_with("lines=3"));
    assert!(summary("close").ends_with("reaped=yes"));
}
