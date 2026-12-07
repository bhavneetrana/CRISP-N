"""DragonNet: the deep-learning CATE learner.

Architecture (Shi, Blei & Veitch, NeurIPS 2019), adapted for tabular survey data:

                     +--> propensity head  -> e(x)
    x -> shared Phi -+--> outcome head 0   -> mu_0(x)
                     +--> outcome head 1   -> mu_1(x)
                        \\-> targeted regularisation (epsilon)

Two properties matter for CRISP-N:

1. The shared representation Phi is trained to predict treatment as well as
   outcome, so it is forced to retain the confounding information a pure yield
   network would discard. A network trained only to predict yield can drop
   exactly the variables that identify the effect.
2. Targeted regularisation adds a perturbation term whose stationary point makes
   the estimator satisfy the efficient influence-function equation, i.e. it is
   asymptotically the same first-order-correct quantity the DR-learner targets.

Deliberately CPU-sized: two hidden layers, batch norm, early stopping. On ~15k
rows it trains in seconds, so the deep model is a fair comparison rather than a
differently-resourced one.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
import torch.nn as nn
from sklearn.preprocessing import StandardScaler


@dataclass
class DragonNetConfig:
    hidden: int = 128
    head_hidden: int = 64
    dropout: float = 0.12
    lr: float = 1e-3
    weight_decay: float = 1e-4
    epochs: int = 180
    batch_size: int = 512
    patience: int = 20
    alpha_treatment: float = 1.0      # weight on the propensity loss
    beta_targeted: float = 1.0        # weight on targeted regularisation
    val_fraction: float = 0.15
    seed: int = 0


class _Net(nn.Module):
    def __init__(self, d_in: int, cfg: DragonNetConfig):
        super().__init__()
        self.phi = nn.Sequential(
            nn.Linear(d_in, cfg.hidden), nn.BatchNorm1d(cfg.hidden), nn.ELU(),
            nn.Dropout(cfg.dropout),
            nn.Linear(cfg.hidden, cfg.hidden), nn.BatchNorm1d(cfg.hidden), nn.ELU(),
        )
        # Propensity reads the representation through a *linear* map only. This
        # is the standard DragonNet choice: a high-capacity propensity head
        # would let the network satisfy the treatment loss without keeping the
        # confounders inside Phi.
        self.prop = nn.Linear(cfg.hidden, 1)

        def head():
            return nn.Sequential(
                nn.Linear(cfg.hidden, cfg.head_hidden), nn.ELU(),
                nn.Linear(cfg.head_hidden, cfg.head_hidden), nn.ELU(),
                nn.Linear(cfg.head_hidden, 1),
            )

        self.y0, self.y1 = head(), head()
        self.epsilon = nn.Parameter(torch.zeros(1))

    def forward(self, x):
        h = self.phi(x)
        return self.y0(h).squeeze(-1), self.y1(h).squeeze(-1), self.prop(h).squeeze(-1)


class DragonNet:
    """sklearn-flavoured wrapper exposing fit / predict_cate / predict_nuisances."""

    def __init__(self, cfg: DragonNetConfig | None = None):
        self.cfg = cfg or DragonNetConfig()
        self.net: _Net | None = None
        self.x_scaler = StandardScaler()
        self.y_mean_ = 0.0
        self.y_std_ = 1.0
        self.history_: list[dict] = []

    # ---------------------------------------------------------------- fitting
    def fit(self, X, T, Y):
        cfg = self.cfg
        torch.manual_seed(cfg.seed)
        rng = np.random.default_rng(cfg.seed)

        X = self.x_scaler.fit_transform(np.asarray(X, dtype=np.float32))
        T = np.asarray(T, dtype=np.float32).ravel()
        Y = np.asarray(Y, dtype=np.float32).ravel()
        self.y_mean_, self.y_std_ = float(Y.mean()), float(Y.std() + 1e-8)
        Yz = (Y - self.y_mean_) / self.y_std_

        n = len(Y)
        idx = rng.permutation(n)
        n_val = max(int(cfg.val_fraction * n), 256) if n > 2000 else int(0.2 * n)
        val_idx, tr_idx = idx[:n_val], idx[n_val:]

        def to_t(a):
            return torch.as_tensor(a)

        Xtr, Ttr, Ytr = to_t(X[tr_idx]), to_t(T[tr_idx]), to_t(Yz[tr_idx])
        Xva, Tva, Yva = to_t(X[val_idx]), to_t(T[val_idx]), to_t(Yz[val_idx])

        self.net = _Net(X.shape[1], cfg)
        opt = torch.optim.AdamW(self.net.parameters(), lr=cfg.lr,
                                weight_decay=cfg.weight_decay)
        sched = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, factor=0.5, patience=8)
        bce = nn.BCEWithLogitsLoss()

        best, best_state, bad = np.inf, None, 0
        for epoch in range(cfg.epochs):
            self.net.train()
            order = torch.randperm(len(Ytr))
            for s in range(0, len(order), cfg.batch_size):
                b = order[s:s + cfg.batch_size]
                if len(b) < 8:
                    continue
                xb, tb, yb = Xtr[b], Ttr[b], Ytr[b]
                y0, y1, logit = self.net(xb)
                yhat = torch.where(tb > 0.5, y1, y0)

                loss_y = ((yhat - yb) ** 2).mean()
                loss_t = bce(logit, tb)

                # targeted regularisation
                e = torch.clamp(torch.sigmoid(logit), 0.02, 0.98)
                h = tb / e - (1 - tb) / (1 - e)
                y_pert = yhat + self.net.epsilon * h
                loss_tr = ((y_pert - yb) ** 2).mean()

                loss = loss_y + cfg.alpha_treatment * loss_t + cfg.beta_targeted * loss_tr
                opt.zero_grad()
                loss.backward()
                opt.step()

            self.net.eval()
            with torch.no_grad():
                y0, y1, logit = self.net(Xva)
                yhat = torch.where(Tva > 0.5, y1, y0)
                v = float(((yhat - Yva) ** 2).mean()
                          + cfg.alpha_treatment * bce(logit, Tva))
            sched.step(v)
            self.history_.append({"epoch": epoch, "val": v})

            if v < best - 1e-5:
                best, bad = v, 0
                best_state = {k: p.detach().clone()
                              for k, p in self.net.state_dict().items()}
            else:
                bad += 1
                if bad >= cfg.patience:
                    break

        if best_state is not None:
            self.net.load_state_dict(best_state)
        self.net.eval()
        self.best_val_ = best
        self.epochs_run_ = len(self.history_)
        return self

    # -------------------------------------------------------------- inference
    def _forward(self, X):
        assert self.net is not None, "call fit() first"
        Xs = self.x_scaler.transform(np.asarray(X, dtype=np.float32))
        with torch.no_grad():
            y0, y1, logit = self.net(torch.as_tensor(Xs))
            e = torch.sigmoid(logit)
        return (y0.numpy() * self.y_std_ + self.y_mean_,
                y1.numpy() * self.y_std_ + self.y_mean_,
                e.numpy())

    def predict_nuisances(self, X):
        """Returns (mu0, mu1, e) on the original yield scale."""
        return self._forward(X)

    def predict_cate(self, X) -> np.ndarray:
        """CATE on the CRISP-N sign convention: positive = yield LOST by cutting.

        The network is trained with T=1 meaning "keeps full nitrogen", so
        mu_1 - mu_0 is already the loss caused by the reduction.
        """
        mu0, mu1, _ = self._forward(X)
        return mu1 - mu0
