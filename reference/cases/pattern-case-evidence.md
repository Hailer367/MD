# Pattern Case Evidence (Reference Only)

> **Not part of the blind audit package.** The blind playbook (`../blind/AGENTS.md` +
> `../blind/patterns/`) deliberately contains no historical incident names, case IDs,
> transaction hashes, or named loss figures. This appendix preserves the original
> pattern-by-pattern evidence for evaluator/reference use; it must not be copied into a
> blind workspace.

## P01 — AMM Spot Reserve Price

| ID | Protocol | How spot was abused |
|---|---|---|
| O006 | Harvest Finance | Curve y-pool imbalance → fToken mint/redeem ~30× in 7 min |
| O008 | CheeseBank | Uniswap Cheese price pumped → inflated collateral → borrow stables |
| O015 | PancakeBunny | USDT/BNB and BUNNY/BNB rates → over-mint BUNNY |
| O021 | Indexed Finance | Flash loan knocked index-pool balances out of equilibrium |
| O054 | Roe Finance | Uniswap V2 LP price, no freshness check |
| O089 | UwU Lend | Manipulated 5 of 11 USDe price sources via Curve |
| O101 | Polter Finance | Borrowed BOO, collapsed SpookySwap pool, oracle read $1.37T/BOO |
| O151 | Fox Market | Price snapshot taken before same-tx pool move |
| O166 | YYDS | Proxy traded using live pool reserves without reference price |

Full list: see [`cases/index.md`](index.md) under **P01**.

## P02 — Concentrated-Liquidity slot0 / Tick

| ID | Protocol | Mechanism |
|---|---|---|
| O024 | Vesper Finance | Uniswap V3 oracle returned infinite VUSD price (missing bounds) |
| O026 | Visor Finance | OHM-ETH V3 pool price manipulated via steep liquidity gradient |
| O027 | Float Protocol | Fake V3 position marked FLOAT at trillions USDC/token |
| O127 | Cyrus Finance | Live Pancake V3 spot consumed in withdrawal logic |
| O152 | Arrakis V1 | Vault valued position with `slot0` during mint/burn, no TWAP |
| O157 | Float Protocol | Hypervisor `currentTick()/getTotalAmounts()` manipulated |
| O159 | BeatXswap | V3 `slot0()` sole BTX price; flash dump → excessive BTX contribution |

## P03 — TWAP Construction Flaws

| ID | Protocol | Mechanism |
|---|---|---|
| O040 | Nereus Finance | Newly listed collateral had no TWAP protection; Trader Joe + Curve manipulation |
| O164 | Astroport | Deposits/withdrawals introduced artificial price observations into CL pool oracle |
| O129 | LML Staking | Bought/burned supply to distort TWAP used for reward claims |

## P04 — Share / Receipt / NAV / Conversion-Rate Valuation & Donation

| ID | Protocol | Mechanism |
|---|---|---|
| O006 | Harvest Finance | Curve y-pool imbalance → fToken minted at depressed value, redeemed at normal (~30×) |
| O009 | Warp Finance | Manipulated Uniswap LP collateral valuation |
| O010 | Yearn yDAI | Flash-loaned vault deposit at manipulated exchange rate |
| O023 | CREAM | yUSD price inflated via vault accounting + Curve/Aave composability |
| O035 | Inverse Finance | Flash-borrowed wBTC → Curve tricrypto → yvcrv3crypto LP price inflated |
| O046 | Pando Rings | sBTC-WBTC LP token oracle inflated |
| O049 | Lodestar | Manipulated plvGLP price (1.83 GLP/plvGLP) |
| O069 | Zunami | Donation inflated `total_holdings / token_supply` share price 3.5× |
| O071 | Balancer V2 | ERC4626 linear-pool rate manipulation |
| O109 | Loopscale | Manipulated RateX PT token pricing |
| O111 | Demex | Donation to deprecated dGLP vault inflated GLP redemption rate |
| O120 | FilDA | Glide LP price oracle manipulated |
| O160 | Flamincome | Vault strategy valued Convex-staked Curve LP via `balanceOf` × spot `get_virtual_price` |
| O165 | Hylo | Live vs stored hyloSOL exchange rate discrepancy (~13%) |

## P05 — Read-Only Reentrancy in Price Paths

| ID | Protocol | Mechanism |
|---|---|---|
| O044 | QuickSwap Market XYZ | Read-only reentrancy in Curve LP oracle; flash loan skew → inflated collateral, drained $220K |
| O064 | Conic Finance | Two exploits via read-only reentrancy in CurveLPOracleV2; ~$3.26M + $300K |

## P06 — Stale / Frozen Oracle & Freshness

| ID | Protocol | Mechanism |
|---|---|---|
| O004 | MakerDAO | Oracle failed to update during 43% ETH crash; zero-DAI liquidation auctions |
| O032 | Venus LUNA | Chainlink froze LUNA at $0.10 with hardcoded floor; borrowed against $0.10 LUNA |
| O033 | Blizz Finance | Chainlink LUNA frozen at $0.10; over-borrowed |
| O034 | Anchor | LUNC feed frozen at hardcoded $0.10; deposited bLUNA inflated, borrowed 40M UST |
| O079 | Levana Perps | Pyth staleness + Osmosis fee market; profitable stale-price trades |
| O093 | Zenterest | Price feed not updated for 570 days; MPH priced at ~9.4e14 |
| O106 | KiloEx | Oracle lacked freshness validation and rate limits; open low / close high |
| O112 | Dexodus | Stale but valid Chainlink report; 100× long opened/closed in one tx |
| O147 | Solido Cash | SOLID feed stale → fallback to ~par 0.999 vs 22.2 SUPRA; minted unbacked CASH |

## P07 — Oracle Misconfiguration

| ID | Protocol | Misconfiguration |
|---|---|---|
| O001 | Synthetix | KRW feed 1000× high due to API redundancy outage |
| O056 | Tender Finance | Misconfigured GMX oracle; borrowed against 1 GMX |
| O059 | Yearn yUSDT | Oracle pointed at Fulcrum USDC instead of USDT |
| O078 | Venus | Binance Oracle fed snBNB at $77B |
| O083 | WOOFi | Missing Chainlink fallback in proactive MM pricing |
| O096 | LeadBlock Morpho | PAXG/USDC `SCALE_FACTOR` 10^12× wrong |
| O098 | Shoebill | solvBTC oracle misconfiguration |
| O110 | Term Finance | Decimal precision mismatch in tETH oracle |
| O114 | Peapods | WETH/aspLONGsUSDe price misconfig in user-created pod |
| O118 | Moonwell | wrstETH priced ~$5.8M instead of ~$2k |
| O122 | Moonwell | cbETH oracle missing exchange rate (~$1.12 vs $2,200) |
| O125 | Ploutos | BTC/USD feed used for USDC (~10^12× discrepancy) |
| O126 | Aave V3 | CAPO snapshot wstETH 1.1939 vs 1.228 → liquidations |
| O131 | Silo V2 | Immutable oracle wstUSR 1.133 vs market 0.12 |
| O134 | Singularity | Misconfigured oracle price validation |
| O143 | Edel | Missing price fallback for wGOOGLx (~7,700% inflation) |
| O146 | 42DAO | Spotter fake low BTCB price; no drawdown limit / floor |
| O156 | Weft V2 | Default PriceFeed valued HUG ~10M× too high |

## P08 — Oracle Update Authority / Signer

| ID | Protocol | Mechanism |
|---|---|---|
| O017 | Zerogoki | Legitimate keys signed a price payload with crafted token swap amounts; validation bypass |
| O055 | BonqDAO | Staked 10 TRB to become TellorFlex reporter, posted arbitrary wALBT price |
| O091 | Rho Markets | Private key compromise → transferred oracle contract ownership |
| O117 | Typus Perp | `update_v2` missing assertion + improper access control → arbitrary pair price |
| O121 | Makina | Permissionless oracle updates + synchronous Curve spot + Weiroll paths |
| O154 | Virtue | Replaced signing keys of all 14 Switchboard guardians → arbitrary IOTA price |
| O155 | Full Sail | Compromised Switchboard oracle data on Sui (cross-check bypassed) |

## P09 — Off-Chain / Order-Book / Internal AMM / Predictable Update

| ID | Protocol | Mechanism |
|---|---|---|
| O123 | Velar Perps | Predictable BTC/MUSD oracle updates; systematic trading around timing (~$72M volume) |
| O115 | Odin.Fun | Internal AMM lacked external oracle; worthless deposits + self-trading inflated value |
| O132 | Denaria vAMM | Flash loan one-sided liquidity skewed vAMM ratio → oversized PnL |
| O158 | Secured Finance | `getMarketUnitPrice()` from block total fills / future value; self-traded both sides |
| O162 | Papertrade | Hyperliquid ETH order-book midpoint used for leveraged PnL, no TWAP/deviation |
| O163 | Hegic | Off-chain pricing module supplied wrong prices → mispriced puts paid $1M |

## P10 — Thin-Liquidity / Few-Source Oracle

| ID | Protocol | Mechanism |
|---|---|---|
| O014 | Venus Protocol | XVS spot pumped $70→$143 on thin centralized venues; borrowed 2,000 BTC + 5,700 ETH |
| O042 | Mango Markets | $5M MANGO perp position + spot pump → $423M collateral; $110M+ withdrawn |
| O043 | Moola Market | Low-liquidity MOO oracle inflated collateral; $8.4M drained |
| O070 | Harbor Protocol | Low-liquidity cSwap prices for stOSMO/LUNA/WMATIC |
| O124 | Blend Pools V2 | Thin USTRY pumped $1.06→$106.74; drained $10.97M |
| O144 | Bonzo Lend | 250 SAUCE (~$5) pushed 12 orders of magnitude → borrowed $9M |
| O153 | Moonwell | Illiquid MAMO spot inflated; borrowed cbBTC/ETH/USDC/wstETH |
| O161 | Nostra | NSTR illiquid market, oracle had only 2 sources; borrowed $3.5M |

## P11 — Reward / Payout / Interest Consumer

| ID | Protocol | Mechanism |
|---|---|---|
| O018 | Dot.Finance | Inflated `performanceFee` via Cake injection → excessive pink mint |
| O039 | EGD Finance | Reward calc used live USDT/EGD ratio; flash pump → excess rewards |
| O084 | ZongZiFa | Inflated token price → invitation rewards (~391 WBNB) |
| O094 | Caterpillar Coin | Repeated add/remove liquidity at inflated CUT price → rewards; $1.4M |
| O108 | ACB | Staking reward manipulated via spot oracle |
| O128 | TUR Staking | Pool inflated spot → oversized rewards |
| O129 | LML Staking | Bought/burned supply to twist TWAP → inflated reward claims ($950K) |
| O130 | WhaleBit | Same-tx spot dump → redemption payouts inflated 14–16% |
| O137 | IEXCBP | Pancake live spot used for USD reward withdrawal; recycled helper accounts |
| O142 | DLMC | Flash loan price manipulation → inflated referral reward redemption |
| O139 | ElevateFi | Spot-pumped staking recorded $2.5M principal for 713 EFI, repeated 100× |
| O148 | LOOPSDAO | Donate-and-sync inflated price used to compute interest owed; paid out USDC |

## P12 — Perp / Options / Liquidation Settlement

| ID | Protocol | Mechanism |
|---|---|---|
| O068 | Cypher | Repeated buy/sell at manipulated prices drained $1.035M |
| O136 | BoostHook | Manipulated ETH/PERP UniV4 pool; `MAX_LIQS_PER_BLOCK` left toxic longs → bad debt |
| O042 | Mango Markets | Perp + spot pump made $423M collateral; $115M borrowed |
| O106 | KiloEx | ETH/USD oracle without freshness/rate limits; open low, close high ($7.5M) |
| O112 | Dexodus | Stale report allowed 100× long open/close same tx (~$291K) |
| O132 | Denaria vAMM | Skewed vAMM → oversized PnL ($165K) |
| O146 | 42DAO | Fake low BTCB price; liquidations of healthy vaults at far-below market |
| O162 | Papertrade | Order-book midpoint settlement, no TWAP/deviation ($1.28M) |
| O163 | Hegic | Off-chain pricing module → mispriced puts paid >$1M |

## P13 — Price-Consumer Accounting Edge Case

| ID | Protocol | Mechanism |
|---|---|---|
| O053 | ElasticSwap | `addLiquidity` constant-K vs `removeLiquidity` balance inconsistency |
| O066 | Neutra Finance | Two LP tokens with same `CMLT-LP` name; swapped between pools for price differential |
| O067 | Uwerx | 1% burn on transfers + `skim()` arbitrage |
| O076 | MicDao | Burned supply to inflate token price then sold |
| O085 | Zest | Repeated collateral entries inflated perceived collateral; $1M |
| O088 | SteamSwap | Reserve balance calculation flaw drained ~$105K |
| O090 | UwU Lend | Reused stolen sUSDe collateral because market not frozen; extra $3.7M |
| O097 | Cryptobottle | Disabled balance checks after callback → arbitrary swap manipulation |
| O113 | FixedTokenBSwap | Attacker-supplied path + fake token `transferFrom` bypass |
| O150 | Bodega Market | Unknown/unconfirmed mechanism involving M-EVIL_ORACLE token |
