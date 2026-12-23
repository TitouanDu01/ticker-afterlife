"""The reader of "Check your data" on the site (site/js/check-read.js), run with node: no browser."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

READER = Path(__file__).resolve().parents[1] / "site" / "js" / "check-read.js"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

START = """
globalThis.TA = {};
require(process.argv[1]);
const S = TA.sheet, stocks = new Set(["GE", "S", "AAPL", "MSFT", "BRK.B", "LOW", "OPEN"]), known = t => stocks.has(t);
const table = text => { text = S.tidy(text); const { sep, skip } = S.separator(text, known); return [...S.records(text.slice(skip), sep)].filter(r => r.some(Boolean)) };
"""


def js(expression, value=None):
    code = f"{START}const x = JSON.parse(process.argv[2]); console.log(JSON.stringify({expression}));"
    out = subprocess.run([NODE, "-e", code, str(READER), json.dumps(value)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def rows(text):
    """(ticker, day) of each row, read the way the page reads them"""
    return [tuple(r) for r in js("""(() => {
        const t = table(x), p = S.plan(t, known), body = t.slice(p.head + 1), order = S.dateOrder(new Set(body.map(r => r[p.date])));
        return body.map(r => [S.readTicker(r[p.tick] || "", known).t, S.readDate(r[p.date] || "", order?.order)?.iso || ""]);
    })()""", text)]


WANT = [("GE", "2015-03-02"), ("AAPL", "2015-03-25")]


@pytest.mark.parametrize("text", [
    "ticker,date\nGE,2015-03-02\nAAPL,2015-03-25\n",
    "GE;02/03/2015\r\nAAPL;25/03/2015\r\n",
    "Date\tClose\tSymbol\n3/2/2015\t25.1\tGE\n3/25/2015\t110.2\tAAPL\n",
    "NYSE:GE|20150302\nAAPL US Equity|20150325\n",
    '\ufeff"company","tic","datadate"\n"General, Inc","ge","02-Mar-2015"\n"Apple ""A""","aapl","25MAR2015"\n',
    "Titre;Jour\nGE;42065\nAAPL;42088\n",
    "sep=;\nticker;date;ret\nGE;2015-03-02 16:00;0,5\nAAPL;2015-03-25 16:00;-0,5\n",
    "GE 2015-03-02\nAAPL 2015-03-25",
])
def test_the_same_two_rows_written_in_many_ways(text):
    assert rows(text) == WANT


def test_the_order_of_day_and_month_comes_from_the_whole_column():
    order = "(({order, sure}) => [order, sure])(S.dateOrder(x))"
    assert js(order, ["02/03/2015", "25/03/2015"]) == ["D", True]
    assert js(order, ["02/03/2015", "03/25/2015"]) == ["M", True]
    assert js(order, ["02/03/2015", "04/03/2015"])[1] is False          # nothing decides: the page asks


def test_one_ticker_written_in_many_ways():
    read = "x.map(t => S.readTicker(t, known)).map(r => r.t || r.why)"
    assert js(read, ["BRK-B", "BRK/B", "brk.b", "BRKb.N", "BRK/B US Equity"]) == ["BRK.B"] * 5
    assert js(read, ["VOD LN Equity", "MC.PA", "", "12.5", "NaN"]) == ["abroad", "abroad", "none", "bad", "none"]


def test_a_price_table_has_one_series_per_ticker():
    kind = "(({kind, series}) => [kind, [...(series || [])]])(S.plan(table(x), known))"
    assert js(kind, "Date,GE,AAPL,S\n2015-03-02,25.1,110.2,5\n2015-03-03,25.2,110.3,5\n") == ["columns", [["GE", [1]], ["AAPL", [2]], ["S", [3]]]]
    assert js(kind, "Date,Open,High,Low,Close,Volume\n2015-03-02,1,2,1,2,900\n")[0] == "long"


def test_a_cell_cannot_run_as_a_formula_and_numbers_stay_numbers():
    cells = js('S.line(x, ",")', ["=1+1", "@SUM(1)", "-2+cmd", "-0.05", "a,b", 'say "hi"'])
    assert cells == '''\'=1+1,\'@SUM(1),\'-2+cmd,-0.05,"a,b","say ""hi"""'''


def test_a_file_that_is_not_a_table_is_refused():
    problem = "S.decode(new Uint8Array(x)).problem"
    for head in ([], [0x50, 0x4B, 3, 4], [0x89, 0x50, 0x4E, 0x47], [0x25, 0x50, 0x44, 0x46], list(b"<html>")):
        assert js(problem, head)
    assert js("S.decode(new Uint8Array(x)).text", list("GE,é".encode("utf-16"))).endswith("GE,é")
