# All 166 Cases — One-Line Mechanism Notes

Compact lookup: case ID → primary/cross patterns → mechanism → original DeFiLlama
description file. `FL` = flash-loan evidence (`desc` / `PoC` / `—` unconfirmed).

| ID | Date | Protocol | Primary | FL | Also | Mechanism |
|---|---|---|---|---|---|---|
| O001 | 2019-06-25 | Synthetix v1+v2 | P07 | — | — | KRW feed reported 1000× high after API redundancy outage → bot exploited mispriced sETH. |
| O002 | 2020-02-15 | Ooki | P01 | desc | — | Flash loans + multi-exchange trades manipulated wrapped BTC price; oracle lacked source diversity. |
| O003 | 2020-02-18 | Ooki | P01 | — | — | Multi-protocol (Kyber/Uniswap/dYdX/Compound) sUSD price manipulation + front-run liquidations. |
| O004 | 2020-03-12 | MakerDAO | P06 | — | — | Oracle stalled in the 43% ETH crash → zero-DAI liquidation auctions left bad debt. |
| O005 | 2020-09-28 | Eminence | P01 | — | — | Bonding-curve price inflated by burning EMN for eAAVE, then withdrawn at manipulated price. |
| O006 | 2020-10-26 | Harvest Finance | P04 | desc | P01 | Curve y-pool imbalance depressed fToken valuation; minted at low value, redeemed at normal ~30×. |
| O007 | 2020-11-14 | ValueDefi | P01 | desc | P04 | Two-stage flash loan skewed Curve stablecoin exchange rates used by MultiStablesVault. |
| O008 | 2020-11-16 | CheeseBank | P01 | desc | — | Uniswap Cheese price pumped → inflated LP collateral → borrowed all stables. |
| O009 | 2020-12-18 | Warp Protocol | P04 | desc | P01 | Uniswap DAI/WETH spot prices inflated LP collateral value → borrowed $7.76M. |
| O010 | 2021-02-05 | Yearn Finance | P04 | desc | P01 | Flash loans manipulated vault exchange rate; deposited at manipulated rate without slippage protection. |
| O011 | 2021-02-12 | BT Finance | P01 | desc | — | Flash-loan oracle price manipulation drained >$1.5M (few public details). |
| O012 | 2021-03-15 | DEUS Finance | P01 | desc | P12 | USDC/DEI oracle manipulated by flash loan → incorrect liquidations due to weak price checks. |
| O013 | 2021-05-12 | xToken | P01 | desc | — | Kyber oracle manipulated → minted xSNXa at wrong price; xBNTa mint accepted any token. |
| O014 | 2021-05-18 | Venus Protocol | P10 | — | P01 | XVS spot pumped $70→$143 on thin venues → inflated collateral, borrowed BTC/ETH; bad debt. |
| O015 | 2021-05-19 | Bunny | P01 | desc | — | PancakeSwap USDT/BNB and BUNNY/BNB rates inflated → over-minted BUNNY, drained WBNB. |
| O016 | 2021-06-21 | Impossible Finance | P01 | desc | — | Fake AAA/BBB token pair created to manipulate pool prices and extract 229.84 ETH. |
| O017 | 2021-08-08 | Zerogoki | P08 | — | — | Price payload carried legitimate signatures but attacker-crafted swap amounts bypassed validation. |
| O018 | 2021-08-25 | Dot.Finance | P11 | desc | P01 | Injected CAKE inflated performanceFee parameter → mintFor minted excessive PINK. |
| O019 | 2021-08-29 | xToken | P01 | desc | — | SNX price pushed down with flash loan + access-control flaw in callFunction → bought SNX cheap. |
| O020 | 2021-09-21 | Vee Finance | P01 | — | — | Fake Pangolin pairs + manipulative trades distorted single oracle source; $34M drained. |
| O021 | 2021-10-14 | Indexed Finance | P01 | desc | P04 | Flash loans knocked DEFI5/CC10 pool balances out of equilibrium; component prices distorted. |
| O022 | 2021-10-23 | Alpha Homora | P01 | — | — | MEV sandwich on Uniswap V2 addLiquidity exploited implicit assumptions / slippage bypass. |
| O023 | 2021-10-27 | CREAM Lending | P04 | desc | P01 | yUSD price inflated via vault accounting + Curve/Aave composability; minted unbacked yUSD collateral. |
| O024 | 2021-11-03 | Vesper Finance | P02 | — | P07 | Uniswap V3 oracle lacked bounds checks → returned infinite VUSD price; unlimited collateral. |
| O025 | 2021-11-23 | Ploutoz | P01 | PoC | — | DOP token price manipulated on BSC and used as collateral to borrow CAKE/ETH/BTCB. |
| O026 | 2021-11-28 | Visor Finance | P02 | — | — | Uniswap V3 OHM-ETH pool price moved; steep liquidity gradient let attacker manipulate LP management. |
| O027 | 2022-01-15 | Float Protocol | P02 | — | P04 | Thin FLOAT/USDC V3 pool + fake position marked FLOAT at trillions USDC → infinite collateral. |
| O028 | 2022-03-15 | DEUS Finance | P01 | desc | P12 | Flash loan moved Solidly/Spirit prices; Muon oracle reported inflated prices → liquidation cascade. |
| O029 | 2022-04-02 | Inverse Finance Frontier | P01 | — | P04 | ETH injected into SushiSwap INV/ETH inflated Keep3r feed → borrowed $15.6M against INV. |
| O030 | 2022-04-12 | Elephant Money | P01 | desc | — | Flash loan manipulated ELEPHANT price + weak flash-loan guards in TRUNK redemption. |
| O031 | 2022-04-28 | DEUS Finance | P01 | desc | P12 | $143M flash loan skewed Solidly DEI/USDC pool, inflating DEI oracle → overborrow. |
| O032 | 2022-05-12 | Venus Protocol | P06 | — | — | Chainlink LUNA frozen with hardcoded $0.10 floor → bought cheap LUNA, borrowed at $0.10. |
| O033 | 2022-05-13 | Blizz Finance | P06 | — | — | Chainlink LUNA froze at $0.10 during Terra collapse → over-borrowed against inflated LUNA. |
| O034 | 2022-05-29 | Anchor | P06 | — | — | LUNC oracle frozen at $0.10 minimum → bLUNA collateral inflated, borrowed 40M UST. |
| O035 | 2022-06-16 | Inverse Finance Frontier | P04 | desc | P01 | Flash-borrowed wBTC → Curve tricrypto → yvcrv3crypto LP price inflated; borrowed DOLA. |
| O036 | 2022-06-22 | pandorachainDAO | P01 | desc | — | Flash loan artificially manipulated asset prices for profit (~$128K; limited public detail). |
| O037 | 2022-07-13 | SpaceGodzilla | P01 | desc | — | Borrowed BUSD, pumped SpaceGodzilla on PancakeSwap, sold back for 25,378 BUSD profit. |
| O038 | 2022-07-28 | Nirvana V1 | P01 | desc | — | Flash loan from Solend manipulated ANA oracle → minted ANA cheaply, swapped for USDT. |
| O039 | 2022-08-07 | EGD Finance | P11 | desc | P01 | Reward calculation used live USDT/EGD PancakeSwap ratio; flash pump inflated EGD rewards. |
| O040 | 2022-09-06 | Nereus Finance | P03 | PoC | P01 | New collateral listed without TWAP protection; Trader Joe + Curve prices manipulated. |
| O041 | 2022-10-06 | RES Token | P01 | desc | — | Repeated thisAtoB swaps manipulated pool price for profit (~$290K). |
| O042 | 2022-10-11 | Mango Markets V3 | P10 | — | P12 | $5M MANGO perp/spot pump created $423M collateral on thin market → borrowed $110M+. |
| O043 | 2022-10-18 | Moola Market | P10 | — | — | Low-liquidity MOO oracle inflated collateral → borrowed and drained $8.4M. |
| O044 | 2022-10-24 | QuickSwap Market | P05 | desc | P04 | Read-only reentrancy in Curve LP oracle allowed inflated collateral valuation on Market XYZ. |
| O045 | 2022-11-02 | Save | P01 | — | P10 | USDH on Saber pushed to ~$15; attacker locked Saber account to block arbitrage, bad debt on Solend. |
| O046 | 2022-11-06 | Pando Rings | P04 | — | P01 | sBTC-WBTC LP token value inflated in oracle → borrowed against inflated collateral. |
| O047 | 2022-12-01 | APC | P01 | desc | — | Flash loan inflated APC token price → profitable swaps (~$6K). |
| O048 | 2022-12-05 | BBOX | P01 | desc | — | Flash loan moved BBOX price on DEX → profitable swaps (loss unreported). |
| O049 | 2022-12-10 | Lodestar V0 | P04 | desc | P01 | plvGLP price manipulated to 1.83 GLP/plvGLP → borrowed all platform liquidity ($6.9M). |
| O050 | 2022-12-10 | MU&MUG | P01 | desc | — | Flash loan manipulated MU/MUG bond-bank prices → $57K drained. |
| O051 | 2022-12-10 | TiFi | P01 | desc | — | Flash loan moved TIFIToken price → profitable DEX swaps (~$43.5K). |
| O052 | 2022-12-12 | BGLD | P01 | desc | — | Flash loan inflated BGLD price → profitable PancakeSwap swap (~$18K). |
| O053 | 2022-12-13 | ElasticSwap | P13 | PoC | P04 | addLiquidity used constant-K accounting while removeLiquidity used pool balance; drained $854K. |
| O054 | 2023-01-11 | Roe Finance | P01 | desc | P06 | Uniswap V2 LP price manipulated via flash loan; no freshness check on oracle. |
| O055 | 2023-02-01 | BonqDAO | P08 | — | — | Staked 10 TRB as Tellor reporter, posted arbitrary wALBT price; minted BEUR and liquidated troves. |
| O056 | 2023-03-07 | Tender Finance | P07 | — | — | Misconfigured GMX oracle let attacker borrow against 1 GMX (~$70) collateral. |
| O057 | 2023-03-08 | DKP | P01 | desc | — | Oracle relied on USDT-DKP pair ratio; small swaps caused huge price shifts. |
| O058 | 2023-03-17 | ParaSpace Lending V1 | P01 | PoC | P02 | AutoCompoundApe price manipulation allowed borrowing with insufficient BAYC collateral. |
| O059 | 2023-04-13 | Yearn Finance | P07 | PoC | — | Oracle pointed at Fulcrum USDC instead of USDT → minted 1.2 quadrillion yUSDT. |
| O060 | 2023-04-28 | 0vix | P01 | desc | P04 | Flash loan manipulated vGSHT/Curve pricing → inflated collateral + liquidation cascade. |
| O061 | 2023-05-12 | LW Token | P01 | desc | — | USDT market address manipulated LW price on PancakeSwap LW-BUSD pair. |
| O062 | 2023-05-28 | Jimbos Protocol | P01 | desc | P04 | Flash loan manipulated JIMBO price; shift/conversion logic lacked slippage protection. |
| O063 | 2023-06-27 | Themis Protocol | P01 | desc | P04 | DEX spot price used for BLP valuation; flash-loaned wstETH swaps inflated collateral. |
| O064 | 2023-07-22 | Conic Finance | P05 | PoC | P04 | Read-only reentrancy in CurveLPOracleV2 manipulated LP price during pool callback. |
| O065 | 2023-07-26 | Carson DeFi | P01 | desc | — | Flash loan moved prices across connected pools; captured temporary imbalance. |
| O066 | 2023-08-01 | Neutra Finance | P13 | PoC | P04 | Two LP tokens sharing CMLT-LP name mapped to wrong pools; price differential exploited. |
| O067 | 2023-08-02 | Uwerx | P13 | desc | P01 | 1% burn on transfer + skim() created pool imbalance arbitraged for 176 ETH. |
| O068 | 2023-08-07 | Cypher | P12 | desc | P09 | Flash-loan price inflation + repeated buy/sell at manipulated prices exploited economic model. |
| O069 | 2023-08-13 | Zunami Protocol | P04 | desc | — | Donation inflated calcTokenPrice (total_holdings/token_supply), boosted UZD 3.5× before withdrawal. |
| O070 | 2023-08-19 | Harbor Protocol | P10 | — | P01 | Low-liquidity cSwap prices for stOSMO/LUNA/WMATIC manipulated → borrowed CMST. |
| O071 | 2023-08-27 | Balancer V2 | P04 | PoC | P01 | ERC4626 linear-pool token rate manipulated to drain boosted pool liquidity. |
| O072 | 2023-08-29 | EAC | P01 | desc | — | DODO X flash loan pumped EAC on PancakeSwap, then sold inflated position. |
| O073 | 2023-10-12 | BlackHole Token | P01 | desc | — | 22M USDT swapped through pair to inflate token price, then drained protocol. |
| O074 | 2023-10-13 | Beluga | P01 | PoC | — | Pool balance manipulation across AMM drained ~$175K. |
| O075 | 2023-10-13 | Platypus Finance | P01 | desc | — | Slippage calculations across liquidity pools manipulated with flash loans, drained ~$2.2M. |
| O076 | 2023-10-18 | MicDao | P13 | PoC | P01 | Attacker burned tokens to shrink total supply, inflating price, then sold. |
| O077 | 2023-12-06 | ElephantStatus | P01 | desc | — | Flash-loaned BUSD→WBNB manipulation of pool price extracted ~$165K. |
| O078 | 2023-12-11 | Venus Protocol | P07 | — | — | Binance Oracle fed snBNB at $77B → thin-liquidity buys + unintended liquidations. |
| O079 | 2023-12-27 | Levana Perps | P06 | — | P12 | Pyth price staleness + Osmosis fee market allowed profitable stale-price trades. |
| O080 | 2024-01-04 | Gamma | P01 | desc | P04 | Deposit thresholds too wide (−50%/+100%); flash-loan price swings drained vaults (~$4.5M). |
| O081 | 2024-01-28 | Goledo | P01 | desc | — | 11M CFX flash loan bought 24.6M PPI, inflating price used as collateral to borrow CFX. |
| O082 | 2024-02-24 | BlueBerry | P01 | desc | — | Borrowing enabled early; 1 WETH flash loan deposited to manipulate oracle, overborrowed 457 ETH. |
| O083 | 2024-03-05 | WOOFi Swap | P07 | desc | P01 | Missing Chainlink fallback in proactive MM; 7.7M WOO flash loan crashed price for ~$8.75M. |
| O084 | 2024-03-25 | ZongZiFa | P11 | PoC | P01 | Inflated token price to exploit invitation-reward mechanism (~391 WBNB). |
| O085 | 2024-04-12 | Zest | P13 | — | — | Repeated collateral entries inflated perceived collateral value; borrowed 322K STX. |
| O086 | 2024-04-22 | Z123 | P01 | desc | — | Flash loan manipulated Z123 trading pair price for ~$136K extraction. |
| O087 | 2024-05-07 | SATURN | P01 | desc | — | Transfer logic called sync before processing incoming tokens; flash loan manipulated reserves. |
| O088 | 2024-06-07 | SteamSwap | P13 | PoC | — | Reserve balance calculation flaw manipulated STM pools (~$105K). |
| O089 | 2024-06-10 | UwU Lend | P01 | desc | P04 | $3.8B flash loans corrupted 5 of 11 USDe price sources via Curve pools; ~$20M drained. |
| O090 | 2024-06-13 | UwU Lend | P13 | PoC | P01,P04 | Second exploit reused stolen sUSDe collateral because market wasn't frozen / permissions not revoked. |
| O091 | 2024-07-19 | Rho Markets | P08 | — | — | Private key compromise → oracle contract ownership transferred, price feeds manipulated. |
| O092 | 2024-07-21 | UtopiaSphere | P01 | desc | — | swapBurn mechanism + flash loans manipulated UPS price and drained PancakeSwap pair. |
| O093 | 2024-08-16 | Zenterest | P06 | PoC | P07 | Price feed stale for 570 days (MPH at ~9.4e14) → excessive borrows. |
| O094 | 2024-09-10 | Caterpillar Coin | P11 | desc | P01 | Repeated add/remove liquidity earned rewards at inflated CUT price; ~$1.4M drained. |
| O095 | 2024-10-01 | FireToken | P01 | PoC | — | Auto-burn on pair transfers changed reserves, letting attacker swap FireTokens for overpriced ETH. |
| O096 | 2024-10-14 | LeadBlock's Morpho Blue Market | P07 | PoC | — | PAXG/USDC oracle SCALE_FACTOR off by 10^12 → $350 deposit withdrew ~$250K. |
| O097 | 2024-10-24 | Cryptobottle | P13 | — | — | Balance checks disabled after callback allowed arbitrary swaps / NAS price manipulation. |
| O098 | 2024-10-30 | Shoebill Finance | P07 | — | — | Oracle misconfiguration while adding solvBTC let attacker borrow with minimal collateral. |
| O099 | 2024-11-10 | BGM | P01 | — | — | Granted spot-price reliance enabled manipulation and >$450K extraction. |
| O100 | 2024-11-14 | vETH | P01 | PoC | — | Manipulable price dependency / oracle allowed value extraction (~$447K). |
| O101 | 2024-11-16 | Polter Finance | P01 | desc | P10 | 1.4M BOO flash loan collapsed SpookySwap; oracle valued BOO at $1.37T → massive loans. |
| O102 | 2024-12-18 | HarryPotterObamaSonic10Inu | P01 | — | — | Pool reserve / price function manipulation drained 84.7 ETH. |
| O103 | 2025-02-01 | Sirio Finance | P01 | desc | — | Flash-loan oracle manipulation; public technical details limited (~$2M). |
| O104 | 2025-03-20 | BBXToken | P01 | — | — | Burn-to-dead + sync on transfers manipulated PancakeSwap reserves. |
| O105 | 2025-03-27 | Vicuna Lending | P01 | — | — | Oracle manipulation drained S Market and Stablecoin Market (~$700K). |
| O106 | 2025-04-14 | KiloEx | P06 | — | P12 | ETH/USD oracle lacked freshness and rate limits; opened low, closed high (~$7.5M). |
| O107 | 2025-04-18 | Numa | P01 | desc | P04 | cNuma collateral valuation lacked spot-manipulation protection; flash-minted nuBTC distorted prices. |
| O108 | 2025-04-24 | ACB | P11 | — | — | Spot-price oracle manipulation inflated staking reward calculations. |
| O109 | 2025-04-26 | Loopscale | P04 | — | P07 | Manipulated RateX PT token pricing enabled undercollateralized loans (~$5.8M). |
| O110 | 2025-04-26 | Term Finance | P07 | — | — | Decimal precision mismatch in tETH oracle triggered wrongful liquidations (~918 ETH). |
| O111 | 2025-05-16 | Demex | P04 | — | P01 | Donation to deprecated fsGLP/dGLP vault inflated GLP rate used as collateral. |
| O112 | 2025-05-26 | Dexodus Finance | P06 | — | P12 | Stale but valid Chainlink report allowed 100× long open/close same tx (~$291K). |
| O113 | 2025-06-15 | FixedTokenBSwap | P13 | — | — | Attacker-supplied path + fake token transferFrom bypassed price check. |
| O114 | 2025-07-08 | Peapods Finance | P07 | — | — | WETH/aspLONGsUSDe price misconfigured in user-created pod → ~$207K. |
| O115 | 2025-08-12 | Odin.Fun | P09 | — | P01 | Worthless-token deposits + self-trading inflated internal AMM value (no external oracle). |
| O116 | 2025-09-18 | New Gold Protocol | P01 | desc | — | Single Uniswap pair spot price flash-manipulated; transaction limits bypassed, $1.9M drained. |
| O117 | 2025-10-15 | Typus Perp | P08 | — | — | update_v2 lacked assertion/access control → attacker set arbitrary pair prices. |
| O118 | 2025-11-04 | Moonwell Lending | P07 | desc | — | Chainlink wrstETH mispriced at ~$5.8M; flash-loan borrows against false collateral. |
| O119 | 2025-11-10 | DRLVaultV3 | P01 | PoC | P02 | Uniswap spot manipulation forced vault swapToWETH to buy at inflated price. |
| O120 | 2025-12-26 | FilDA | P04 | — | — | Glide LP price oracle manipulated on Elastos; drained ELA/USDC. |
| O121 | 2026-01-20 | Makina | P08 | desc | P01 | Permissionless oracle update + synchronous Curve spot + pre-approved Weiroll paths; $4.2M. |
| O122 | 2026-02-15 | Moonwell Lending | P07 | PoC | — | cbETH oracle missing exchange-rate multiply ($1.12 vs ~$2,200) → abnormal liquidations/borrows. |
| O123 | 2026-02-19 | Velar Perps | P09 | — | P06 | Predictable BTC/MUSD oracle update timing exploited via systematic trading (~$401K). |
| O124 | 2026-02-22 | Blend Pools V2 | P10 | — | P01 | Thin USTRY market pumped $1.06→$106.74; lacked liquidity checks/anomaly detection ($10.97M). |
| O125 | 2026-02-26 | Ploutos Money | P07 | — | — | BTC/USD feed used for USDC (~10^12× discrepancy) → borrowed 187 ETH for 8 USDC. |
| O126 | 2026-03-12 | Aave V3 | P07 | — | — | CAPO snapshot wstETH 1.1939 vs 1.228 → liquidated 34 healthy E-Mode positions (~$862K). |
| O127 | 2026-03-22 | Cyrus Finance | P02 | — | P01 | Live Pancake V3 spot in withdrawal logic, no TWAP; $5M drained. |
| O128 | 2026-03-26 | TUR Staking | P11 | — | — | Thin TUR-NOBEL pool spot inflated reward calculations via referral account (~$133K). |
| O129 | 2026-03-31 | LML/USDT staking protocol | P11 | — | P03 | Bought nearly all LML, burned tokens, manipulated TWAP, claimed inflated staking rewards. |
| O130 | 2026-03-31 | WhaleBit | P11 | desc | P01 | Same-tx flash dump of CES into Algebra pool depressed spot, inflating staking redemption payouts. |
| O131 | 2026-04-03 | Silo V2 | P07 | — | P04 | Immutable oracle priced wstUSR at 1.133 vs market 0.12 + missing share-mint accounting. |
| O132 | 2026-04-05 | Denaria vAMM | P09 | desc | P12 | Flash-loan one-sided liquidity skewed vAMM ratio, oversized PnL without manipulation guard. |
| O133 | 2026-04-16 | Rhea Lend | P01 | — | — | Attacker deployed fake tokens + 8 Ref pools; oracle accepted attacker-created pool prices. |
| O134 | 2026-04-27 | Singularity Finance | P07 | PoC | P01 | Misconfigured oracle price validation let DEX pair manipulation inflate collateral. |
| O135 | 2026-05-01 | Sharwa.Finance | P01 | PoC | — | Incorrect oracle price data exploited to extract value (~$32.85K). |
| O136 | 2026-05-12 | BoostHook | P12 | desc | P01 | UniV4 ETH/PERP pool manipulated; leveraged longs opened then reversed; MAX_LIQS_PER_BLOCK left bad debt. |
| O137 | 2026-05-12 | IEXCBP | P11 | desc | — | Pancake live spot used to value USD rewards; recycled flash capital via helper accounts drained rewards. |
| O138 | 2026-05-17 | SEA Token | P01 | PoC | — | Suspected price/liquidity manipulation on Arbitrum (~$153K; mechanism partly unconfirmed). |
| O139 | 2026-05-19 | ElevateFi | P01 | desc | P11 | Uniswap V2 spot pump made staking record $2.5M principal for 713 EFI, repeated 100×. |
| O140 | 2026-05-31 | AROS | P01 | PoC | — | Suspected oracle/liquidity manipulation drained AROS/USDT PancakeSwap pair (~$295K). |
| O141 | 2026-06-19 | JB | P01 | desc | — | Burn/sync helpers repeatedly skewed Pancake reserves; arbitraged USDT out (~$50K). |
| O142 | 2026-06-24 | DLMC | P11 | desc | P01 | Flash-loan price manipulation inflated referral rewards redeemed at inflated rate. |
| O143 | 2026-06-30 | Edel | P07 | desc | P01 | wGOOGLx exchange rate / missing oracle fallback inflated xStock collateral ~7,700%. |
| O144 | 2026-07-11 | Bonzo Lend | P10 | — | P08 | 250 SAUCE (~$5) collateral; fabricated Supra price inflated 12 orders → borrowed 6.63M USDC + WHBAR. |
| O145 | 2026-07-15 | Cascade Liquidity Strategy | P01 | — | P12 | Oracle price feed manipulation affected perp vault deposit/withdraw logic (~$1.34M). |
| O146 | 2026-07-21 | 42DAO | P07 | — | P06 | Spotter accepted fake low BTCB price; no drawdown limits/floors triggered healthy vault liquidations. |
| O147 | 2026-07-23 | Solido Cash | P06 | — | — | Stale SOLID feed fell back to ~par 0.999 vs 22.2 SUPRA → minted unbacked CASH. |
| O148 | 2026-08-02 | LOOPSDAO | P01 | desc | P11 | Donate-and-sync inflated Pancake LPD/USDC price, raising interest owed paid by burning LP. |
| O149 | 2026-08-02 | MOKE | P01 | PoC | — | Suspected liquidity-pool manipulation (~$907K); reproduction uses Moolah/Venus flash loans. |
| O150 | 2026-08-14 | Bodega Market | P13 | — | — | Unknown root cause involving M-EVIL_ORACLE token; mechanism undisclosed ($3.6K). |
| O151 | 2026-08-15 | Fox Market | P01 | desc | P13 | FOX spot snapshot read before same-tx pool move; bond minted at stale pre-swap price. |
| O152 | 2026-08-23 | Arrakis V1 | P02 | desc | P04 | Vault valued V3 position via slot0 during mint/burn, no TWAP; 2.94 WETH profit. |
| O153 | 2026-08-27 | Moonwell Lending | P10 | — | P01 | Illiquid MAMO spot inflated; borrowed cbBTC/ETH/USDC/wstETH (~$8.7M). |
| O154 | 2026-08-28 | Virtue | P08 | — | — | Replaced Switchboard guardian keys (all 14), set arbitrary IOTA price; minted VUSD + liquidated. |
| O155 | 2026-08-29 | Full Sail | P08 | — | — | Compromised Switchboard oracle data on Sui bypassed cross-check safeguards. |
| O156 | 2026-08-30 | Weft V2 | P07 | — | P04 | Default PriceFeed valued HUG ~10M× high; re-enabled instant collateral path let attacker borrow. |
| O157 | 2026-08-31 | Float Protocol | P02 | desc | P04 | Uniswap V3 slot0 manipulated; hypervisor currentTick()/getTotalAmounts() mispriced shares. |
| O158 | 2026-09-05 | Secured Finance Lending | P09 | desc | P13 | getMarketUnitPrice from same-block order fills self-traded on both sides to inflate collateral. |
| O159 | 2026-09-09 | BeatXswap | P02 | desc | P01 | V3 slot0 sole BTX price; flash dump manipulated LP mint contributions, drained BTX. |
| O160 | 2026-09-16 | Flamincome | P04 | desc | P01 | Strategy NAV = Convex-staked Curve LP balanceOf × spot virtual price; donation/stake inflated share price. |
| O161 | 2026-09-17 | Nostra Money Market | P10 | — | P01 | Illiquid NSTR spot reached Pragma oracle (2 sources), inflated collateral → borrowed $3.5M. |
| O162 | 2026-10-10 | Papertrade | P09 | — | P12 | Hyperliquid order-book BBO midpoint without TWAP/deviation settled leveraged PnL; $1.28M. |
| O163 | 2026-11-17 | Hegic | P09 | — | P07 | Off-chain pricing module supplied wrong prices → mispriced ETH puts paid >$1M. |
| O164 | 2026-12-08 | Astroport | P03 | — | — | Deposits/withdrawals injected artificial price observations into CL pool oracle; LP losses. |
| O165 | 2026-12-11 | Hylo Protocol | P04 | desc | P01 | Live vs stored hyloSOL exchange-rate discrepancy (~13%) exploited across 11 flash-loan rounds. |
| O166 | 2026-12-15 | YYDS | P01 | desc | P13 | Proxy traded from pool reserves with no reference price; flash loan skewed YYDS/USDT. |
