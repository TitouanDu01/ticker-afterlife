from ticker_afterlife import observed


def test_spans_closer_than_the_gap_form_one_cluster():
    spans = [("2010-01-01", "2010-03-01"), ("2010-05-01", "2010-06-01"), ("2012-01-01", "2012-02-01")]

    assert observed.clusters(spans) == [("2010-01-01", "2010-06-01"), ("2012-01-01", "2012-02-01")]


def test_best_cluster_is_the_one_sharing_most_days_or_none():
    found = [("2010-01-01", "2010-06-01"), ("2012-01-01", "2012-12-31")]

    assert observed.best_cluster(found, "2010-05-01", "2012-06-30") == ("2012-01-01", "2012-12-31")
    assert observed.best_cluster(found, "2011-01-01", "2011-06-30") is None
