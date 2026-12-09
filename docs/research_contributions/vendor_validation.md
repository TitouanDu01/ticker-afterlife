# Vendor validation continuation

Four structured public research records are in `vendor_validation.json`. CSI's acquisition and date-quality discoveries are recorded separately in `csi_access.json`; they are not duplicated here.

- **Access dead end resolved:** generic web retrieval rejected Quotelinks' binary content type, but TinyFish extracted the full public 478-row CSV. This was a tool limitation, not unavailable data.
- **Reference quality discovery:** Quotelinks gives SPLK's last trading date as 14 March 2024; Nasdaq explicitly gives 15 March. Its merger and suspension dates are 18 and 19 March. Raw claims were preserved, with a separate primary adjudication.
- **Three primary checks:** ATVI and SGEN dates agree with Nasdaq; SPLK differs. These selected checks do not estimate source-wide error rates. The evaluator creates diagnostics and does not train or alter identity boundaries.
- **Independence question:** 8 symbols overlap Quant-Lodge and 167 overlap royelee. A withheld source is not automatically a representative or unseen-issuer benchmark. The large-company selection and mixed upstream sources remain explicit limitations.

The useful next idea is a typed event-date reconciliation layer backed by primary exchange notices: last trade, merger close, trading suspension, legal delisting and vendor coverage endpoints must remain distinct. This is a proposed research direction, not a claim of established novelty or complete implementation.
