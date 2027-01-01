# Carbon regression inputs

- `pipe-full/` contains the font and Qt helpers used by [test_control.py](../test_control.py) to reproduce the original pipe limit. The source release is `v1.20-stream`.
- `Redirect127.ttf` supplies the baseline glyph counts and table sizes for [test_codec.py](../test_codec.py) and [test_budget.py](../test_budget.py). Its source is at `v1.27-redirect`.
- The PNG files and `robin.json` come from `v1.34-filing-cabinet`. [page.py](../../../carbon/page.py) embeds them in the Carbon demo.
- [benchmark](../benchmark) reads the baseline font and launcher directly from the v1.35 Long Division commit into a temporary directory. A shallow checkout may need `git fetch origin tag v1.35-long-division` first.
