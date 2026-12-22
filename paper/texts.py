# Sentences whose content depends on the results. Executed by build.py.
def _T(sc, e, k):
    return T[sc, e][k]


V["guard.text"] = (
    f"Table~\\ref{{tab:stress}} and Fig.~\\ref{{fig:size}}(b) show what the guard buys. Without it, CRISP-N broke its promise in "
    f"{V['hm3.seq.false']} of {V['stress.R']} surveys at weight $-0.3$ and in {V['hm6.seq.false']} at $-0.6$. With $k=1$ the counts fell to "
    f"{V['hm3.g1.false']} and {V['hm6.g1.false']}, with $k=1.5$ to {V['hm3.g15.false']} and {V['hm6.g15.false']}, and with $k=2$ to "
    f"{V['hm3.g2.false']} and {V['hm6.g2.false']}. The price is paid in every survey, including those without hidden bias: the nitrogen released fell from "
    f"{A['seq']['N']:.1f} to {A['g1']['N']:.1f}, {A['g15']['N']:.1f} and {A['g2']['N']:.1f}~kg/ha for $k=1$, $1.5$ and $2$.")

V["strict.text"] = (
    f"A simpler guard promises 5\\% but tests at a stricter tolerance. Testing at 2\\% gave a broken promise in "
    f"{_T('hidden-0.3','0.02','false')} of {_T('hidden-0.3','0.02','R')} surveys at weight $-0.3$ and in {_T('hidden-0.6','0.02','false')} of "
    f"{_T('hidden-0.6','0.02','R')} at $-0.6$, and released {_T('base','0.02','N'):.1f}~kg/ha without hidden bias. Testing at 3\\% released "
    f"{_T('base','0.03','N'):.1f}~kg/ha but broke the promise in {_T('hidden-0.3','0.03','false')} of {_T('hidden-0.3','0.03','R')} surveys at $-0.3$. "
    f"The two guards protect about equally for what they cost, with the benchmark guard slightly ahead; with {_T('hidden-0.3','0.02','R')} surveys per scenario we cannot tell them apart reliably.")

V["tol.text"] = (
    f"Tightening the test to 2\\% released {_T('base','0.02','N'):.1f}~kg/ha and to 1\\% {_T('base','0.01','N'):.1f}, with no false certificate in "
    f"{_T('base','0.02','R')} surveys at either level.")
