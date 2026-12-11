"""Book details shared by build_print.py (interior) and build_cover.py (cover).
Anything left in [brackets] is a placeholder; the builds print a warning for it."""
TITLE, AUTHOR = "Snowmoon", "Vitalik Buterin"
SOURCE_URL = "https://vitalik.eth.limo/snowmoon/"
REPO_URL = "https://github.com/tbsoc/snowmoon-ebook"
PUB = {
    "publisher": "Bread Cooperative Publishing",
    "isbn": "",  # empty: the copyright page leaves the ISBN line out (KDP accepts this)
    "edition": "First print edition, 2026",
    "modified": "2026",  # year this edition's changes were made (GPL section 5a)
}
