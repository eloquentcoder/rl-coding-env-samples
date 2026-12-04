from ledger import statements


def test_statement_lists_completed_transfers(service):
    service.transfer("k1", "alice", "bob", 10_000)
    service.transfer("k2", "bob", "alice", 2_000)
    service.transfer("k3", "bob", "alice", 50_000)  # rejected
    stmt = statements.build_statement(service.conn, "bob")
    assert [line.direction for line in stmt.lines] == ["in", "out"]
    assert stmt.total_in == 10_000
    assert stmt.total_out == 2_010
    assert stmt.closing_balance_minor == 7_990
    assert "Closing balance: 79.90" in statements.render_text(stmt)
