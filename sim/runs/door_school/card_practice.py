"""Practising with fewer stops, for a flock on the graphics card. The card is quick, but handing it 30,000 tiny jobs a round isn't.

test_card_practice.py says if it still learns the same as school.py. card_timing/make_switch.py puts it in a copy of school.py."""
import torch

torch.backends.cudnn.allow_tf32 = False


def look_back(net, seen, told, memory, fresh):
    """school.py's look_back with her whole memory in one job. A trip that begins in the middle of the piece gets a row of its own, so her memory starts empty there.
    torch.lstm is what torch.nn.LSTM runs. Its weights have the same shapes and order as torch.nn.LSTMCell's.
    allow_tf32 rounds numbers to save time, and put her memory 0.0001 off, so it's turned off."""
    eye, (long, n) = torch.tanh(net.eye(seen)), fresh.shape
    begins = fresh > 0
    begins[0] = True
    row = begins.T.flatten().cumsum(0).view(n, long).T - 1
    when = torch.arange(long, device=fresh.device)[:, None]
    spot = when - torch.where(begins, when, 0).cummax(0).values
    rows, size = int(row[-1, -1]) + 1, eye.shape[2]
    first = [eye.new_zeros(1, rows, size).index_put((torch.zeros_like(row[0]), row[0]), m * (1 - fresh[0])[:, None]) for m in memory]
    cell = net.cell
    kept = torch.lstm(eye.new_zeros(long, rows, size).index_put((spot, row), eye), first, [cell.weight_ih, cell.weight_hh, cell.bias_ih, cell.bias_hh], True, 1, 0.0, True, False, False)[0][spot, row]
    return net.will(torch.cat([eye, kept], 2)), net.worth(torch.cat([told, kept.detach()], 2))[:, :, 0], kept
