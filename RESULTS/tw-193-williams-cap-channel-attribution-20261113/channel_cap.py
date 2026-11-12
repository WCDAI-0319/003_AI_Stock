"""Select which buy channels are subject to the unchanged cap."""
def selected(code, channel):
    if channel not in ('both','neither','stock_only','etf_only'):raise ValueError(channel)
    return channel=='both' or (channel=='stock_only' and str(code)!='0050') or (channel=='etf_only' and str(code)=='0050')
