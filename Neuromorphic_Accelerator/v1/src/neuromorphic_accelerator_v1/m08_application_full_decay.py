"""Exact full-decay application candidate; no saved voltage/current in live evolution."""
from . import m08_application_model as a


def admit(state, params, threshold):
    """Validate actual parameters and saved state, not just a profile label."""
    if (not isinstance(state, a.State) or not isinstance(params, a.Params)
            or type(threshold) is not int or threshold not in (8, 32)
            or params != a.Params(threshold=threshold)
            or state.current != 0 or state.refractory != 0):
        raise ValueError("inadmissible full-decay profile/state")


def step(state, params, received, *, threshold):
    admit(state, params, threshold)
    a.checked(received, -(1 << 63), (1 << 63) - 1)
    work = a.sat(received)
    spike = received > threshold
    return a.State(0, 0 if spike else work, 0, state.spikes + int(spike)), spike


def run(input_weights, output_weights, pixels, *, mode, hidden_params=None, output_params=None):
    """Fresh Track A frame. Only counts and prior hidden spike IDs affect evolution."""
    w1 = a.matrix(input_weights, a.HIDDEN, a.PIXELS)
    w2 = a.matrix(output_weights, a.OUTPUTS, a.HIDDEN)
    if mode not in ("host_current", "event_csr"):
        raise ValueError("input mode")
    hp = tuple(hidden_params if hidden_params is not None else [a.Params()]*a.HIDDEN)
    op = tuple(output_params if output_params is not None else [a.Params(threshold=8)]*a.OUTPUTS)
    if len(hp) != a.HIDDEN or len(op) != a.OUTPUTS:
        raise ValueError("parameter geometry")
    params = hp + op
    thresholds = (32,)*a.HIDDEN + (8,)*a.OUTPUTS
    for param, threshold in zip(params, thresholds):
        admit(a.State(), param, threshold)
    tables = (a.csr(w1), a.csr(w2)) if mode == "event_csr" else None
    counts = [0]*len(params)
    previous = ()
    trace = []
    for tick, events in enumerate(a.schedule(pixels)):
        if tables is None:
            currents = a.gather_dense(w1, events) + a.gather_dense(w2, previous)
        else:
            currents = (a.gather_csr(tables[0], events, a.HIDDEN)
                        + a.gather_csr(tables[1], previous, a.OUTPUTS))
        after, fired = [], []
        for n, (param, threshold, received) in enumerate(zip(params, thresholds, currents)):
            state, spike = step(a.State(spikes=counts[n]), param, received, threshold=threshold)
            counts[n] = state.spikes
            after.append(state)  # observation only; never read back into evolution
            if spike:
                fired.append(n)
        trace.append(dict(tick=tick, external=events, received_hidden=previous,
                          currents=currents, after=tuple(after), spikes=tuple(fired)))
        previous = tuple(n for n in fired if n < a.HIDDEN)
    output_counts = tuple(counts[a.HIDDEN:])
    pages = tuple(a.pack_page(i, a.TICKS, list(zip(after[i*7:(i+1)*7], params[i*7:(i+1)*7])))
                  for i in range(6))
    return dict(trace=tuple(trace), counts=output_counts,
                prediction=max(range(a.OUTPUTS), key=output_counts.__getitem__),
                final_pages=pages, dropped_boundary_hidden_spikes=previous)
