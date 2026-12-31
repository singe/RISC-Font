# Carbon regression inputs

- `pipe-full/` contains the font and Qt helpers used by [test_control.py](../test_control.py) to reproduce the original pipe limit. The source release is `v1.20-stream`.
- `Redirect127.ttf` supplies the baseline glyph counts and table sizes for [test_codec.py](../test_codec.py) and [test_budget.py](../test_budget.py). Its source is at `v1.27-redirect`.
- The PNG files and `robin.json` come from `v1.34-filing-cabinet`. [page.py](../page.py) embeds them in the Carbon demo.
