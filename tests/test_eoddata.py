"""eoddata.com shows the last two weeks of symbol changes: only changes between US exchanges are kept."""
from ticker_afterlife.sources import eoddata

PAGE = b"""<table>
<tr><th>Date</th><th>From</th><th></th><th>To</th><th></th></tr>
<tr><td>12/21/2026</td><td>NASDAQ</td><td><a href="#">OLDA</a></td><td>NYSE</td><td><a href="#">NEWA</a></td></tr>
<tr><td>12/18/2026</td><td>LSE</td><td>OLDB</td><td>LSE</td><td>NEWB</td></tr>
<tr><td>no date</td><td>NYSE</td><td>OLDC</td><td>NYSE</td><td>NEWC</td></tr>
</table>"""


def test_only_dated_changes_on_us_exchanges_are_read():
    rows = eoddata.parse(PAGE)
    assert rows[["date", "old_ticker", "new_ticker", "exchange"]].values.tolist() == [["2026-12-21", "OLDA", "NEWA", "NYSE"]]


def test_a_page_without_a_table_gives_no_rows():
    assert eoddata.parse(b"<html>Sorry</html>").empty
