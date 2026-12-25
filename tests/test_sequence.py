from atlas.market_data.sequence import SeqResult, SequenceTracker


def test_consecutive_updates_are_accepted():
    tracker = SequenceTracker()
    assert tracker.accept(10) is SeqResult.ACCEPTED
    assert tracker.accept(11) is SeqResult.ACCEPTED
    assert tracker.last_seq == 11


def test_duplicates_and_old_updates_are_ignored():
    tracker = SequenceTracker(last_seq=11)
    assert tracker.accept(11) is SeqResult.DUPLICATE
    assert tracker.accept(9) is SeqResult.DUPLICATE
    assert tracker.last_seq == 11


def test_gap_makes_the_book_unreliable():
    tracker = SequenceTracker(last_seq=11)
    assert tracker.accept(14) is SeqResult.GAP
    assert tracker.last_seq == 11  # номер не сдвигаем: нужна пересборка


def test_after_rebuild_the_stream_can_continue():
    tracker = SequenceTracker(last_seq=11)
    tracker.accept(14)
    tracker.reset(14)
    assert tracker.accept(15) is SeqResult.ACCEPTED
