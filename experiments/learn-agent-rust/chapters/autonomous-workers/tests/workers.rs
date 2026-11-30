//! 工作者场景要另起子进程，所以放在集成测试里，直接运行编译好的程序。
use std::process::Command;

fn summary(scenario: &str) -> String {
    let out = Command::new(env!("CARGO_BIN_EXE_autonomous-workers"))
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
fn one_owner_at_a_time_and_a_crashed_or_stalled_owner_is_replaced() {
    assert!(summary("race").contains("claimed_by=1"));
    assert!(summary("kill-takeover").contains("runs=[completed@2:结果不确定] scans=1 reports=0"));
    assert!(summary("stall-fenced").contains("runs=[completed@2:结果不确定] scans=1 reports=1"));
}
