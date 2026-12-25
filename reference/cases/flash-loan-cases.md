# Flash-Loan Oracle Manipulation Cases

Evidence-based subset of the 166 cases, for prioritizing **flash-loan-funded** oracle
manipulation. A flash loan is the execution mechanism, not a separate attack pattern:
see [`../../blind/patterns/flash-loan-execution.md`](../../blind/patterns/flash-loan-execution.md) and
[`../../blind/AGENTS.md`](../../blind/AGENTS.md).

| Evidence level | Meaning | Cases |
|---|---|---:|
| `explicit` | DeFiLlama description explicitly names a flash loan / flash swap / flash mint / flash liquidity | 77 |
| `poc_evidence` | Curated DeFiHackLabs PoC uses a flash loan/flash swap callback or documents one in comments (description does not say so) | 24 |
| **Total direct evidence** | `FL` column = `desc` or `PoC` | **101** |
| `unconfirmed` | No direct evidence in description or available PoC — not proof a flash loan was absent | 65 |

> PoC evidence means the reproduction uses a flash loan/flash swap; a real incident may
> have used one even when the description and PoC do not mention it. For the strict
> flash-loan-only subset, start with the `explicit` table and verify the attack is atomic
> and profitable after the loan premium (see the execution lens).

## Direct flash-loan evidence by primary pattern (101 cases)

Patterns with no directly evidenced primary case are omitted. Thin-liquidity spot
moves are usually primary P01, so a thin pool can still be flash-loan vulnerable
even when P10 itself has no directly evidenced primary cases.

| Pattern | Name | Total | explicit | poc_evidence |
|---|---|---:|---:|---:|
| P01 | AMM Spot Reserve Price | 59 | 49 | 10 |
| P02 | Concentrated-Liquidity slot0 / Tick | 3 | 3 | 0 |
| P03 | TWAP Construction Flaws | 1 | 0 | 1 |
| P04 | Share / Receipt / NAV / Conversion-Rate Valuation & Donation | 10 | 9 | 1 |
| P05 | Read-Only Reentrancy in Price Paths | 2 | 1 | 1 |
| P06 | Stale / Frozen Oracle & Freshness | 1 | 0 | 1 |
| P07 | Oracle Misconfiguration | 7 | 3 | 4 |
| P08 | Oracle Update Authority / Signer | 1 | 1 | 0 |
| P09 | Off-Chain / Order-Book / Internal AMM | 2 | 2 | 0 |
| P11 | Reward / Payout / Interest Consumer | 7 | 6 | 1 |
| P12 | Perp / Options / Liquidation Settlement | 2 | 2 | 0 |
| P13 | Price-Consumer Accounting Edge Case | 6 | 1 | 5 |

## Explicit in description (77)

| ID | Date | Protocol | Chain | Pattern | Loss | Mechanism | PoC |
|---|---|---|---|---|---|---|---|
| O002 | 2020-02-15 | Ooki | Ethereum | $350,000 | P01 | Flash loans + multi-exchange trades manipulated wrapped BTC price; oracle lacked source diversity. | — |
| O006 | 2020-10-26 | Harvest Finance | Ethereum | $24,000,000 | P04 | Curve y-pool imbalance depressed fToken valuation; minted at low value, redeemed at normal ~30×. | [PoC](../benchmark/dfhl_pocs/2020-10/HarvestFinance_exp.sol) |
| O007 | 2020-11-14 | ValueDefi | Ethereum | $7,400,000 | P01 | Two-stage flash loan skewed Curve stablecoin exchange rates used by MultiStablesVault. | — |
| O008 | 2020-11-16 | CheeseBank | Ethereum | $3,300,000 | P01 | Uniswap Cheese price pumped → inflated LP collateral → borrowed all stables. | — |
| O009 | 2020-12-18 | Warp Protocol | Ethereum | $7,800,000 | P04 | Uniswap DAI/WETH spot prices inflated LP collateral value → borrowed $7.76M. | — |
| O010 | 2021-02-05 | Yearn Finance | Ethereum | $11,000,000 | P04 | Flash loans manipulated vault exchange rate; deposited at manipulated rate without slippage protection. | [PoC](../benchmark/dfhl_pocs/2021-02/Yearn_ydai_exp.sol) |
| O011 | 2021-02-12 | BT Finance | Ethereum | $1,500,000 | P01 | Flash-loan oracle price manipulation drained >$1.5M (few public details). | — |
| O012 | 2021-03-15 | DEUS Finance | Fantom | $3,000,000 | P01 | USDC/DEI oracle manipulated by flash loan → incorrect liquidations due to weak price checks. | — |
| O013 | 2021-05-12 | xToken | Ethereum | $24,000,000 | P01 | Kyber oracle manipulated → minted xSNXa at wrong price; xBNTa mint accepted any token. | — |
| O015 | 2021-05-19 | Bunny | BSC | $45,000,000 | P01 | PancakeSwap USDT/BNB and BUNNY/BNB rates inflated → over-minted BUNNY, drained WBNB. | [PoC](../benchmark/dfhl_pocs/2021-05/PancakeBunny_exp.sol) |
| O016 | 2021-06-21 | Impossible Finance | BSC | $500,000 | P01 | Fake AAA/BBB token pair created to manipulate pool prices and extract 229.84 ETH. | — |
| O018 | 2021-08-25 | Dot.Finance | Binance Smart Chain | $429,724 | P11 | Injected CAKE inflated performanceFee parameter → mintFor minted excessive PINK. | — |
| O019 | 2021-08-29 | xToken | Ethereum | $4,500,000 | P01 | SNX price pushed down with flash loan + access-control flaw in callFunction → bought SNX cheap. | — |
| O021 | 2021-10-14 | Indexed Finance | Ethereum | $16,000,000 | P01 | Flash loans knocked DEFI5/CC10 pool balances out of equilibrium; component prices distorted. | [PoC](../benchmark/dfhl_pocs/2021-10/IndexedFinance_exp.sol) |
| O023 | 2021-10-27 | CREAM Lending | Ethereum | $130,000,000 | P04 | yUSD price inflated via vault accounting + Curve/Aave composability; minted unbacked yUSD collateral. | [PoC](../benchmark/dfhl_pocs/2021-10/Cream_2_exp.sol) |
| O028 | 2022-03-15 | DEUS Finance | Fantom | $3,000,000 | P01 | Flash loan moved Solidly/Spirit prices; Muon oracle reported inflated prices → liquidation cascade. | — |
| O030 | 2022-04-12 | Elephant Money | BSC | $22,200,000 | P01 | Flash loan manipulated ELEPHANT price + weak flash-loan guards in TRUNK redemption. | [PoC](../benchmark/dfhl_pocs/2022-04/Elephant_Money_exp.sol) |
| O031 | 2022-04-28 | DEUS Finance | Fantom | $13,400,000 | P01 | $143M flash loan skewed Solidly DEI/USDC pool, inflating DEI oracle → overborrow. | [PoC](../benchmark/dfhl_pocs/2022-04/deus_exp.sol) |
| O035 | 2022-06-16 | Inverse Finance Frontier | Ethereum | $5,800,000 | P04 | Flash-borrowed wBTC → Curve tricrypto → yvcrv3crypto LP price inflated; borrowed DOLA. | [PoC](../benchmark/dfhl_pocs/2022-06/InverseFinance_exp.sol) |
| O036 | 2022-06-22 | pandorachainDAO | BSC | $128,000 | P01 | Flash loan artificially manipulated asset prices for profit (~$128K; limited public detail). | — |
| O037 | 2022-07-13 | SpaceGodzilla | BSC | $25,379 | P01 | Borrowed BUSD, pumped SpaceGodzilla on PancakeSwap, sold back for 25,378 BUSD profit. | [PoC](../benchmark/dfhl_pocs/2022-07/SpaceGodzilla_exp.sol) |
| O038 | 2022-07-28 | Nirvana V1 | Solana | $3,500,000 | P01 | Flash loan from Solend manipulated ANA oracle → minted ANA cheaply, swapped for USDT. | — |
| O039 | 2022-08-07 | EGD Finance | Binance Smart Chain | $36,000 | P11 | Reward calculation used live USDT/EGD PancakeSwap ratio; flash pump inflated EGD rewards. | [PoC](../benchmark/dfhl_pocs/2022-08/EGD_Finance_exp.sol) |
| O041 | 2022-10-06 | RES Token | BSC | $290,000 | P01 | Repeated thisAtoB swaps manipulated pool price for profit (~$290K). | [PoC](../benchmark/dfhl_pocs/2022-10/RES_exp.sol) |
| O044 | 2022-10-24 | QuickSwap Market | Polygon | $220,000 | P05 | Read-only reentrancy in Curve LP oracle allowed inflated collateral valuation on Market XYZ. | [PoC](../benchmark/dfhl_pocs/2022-10/Market_exp.sol) |
| O047 | 2022-12-01 | APC | BSC | $6,000 | P01 | Flash loan inflated APC token price → profitable swaps (~$6K). | [PoC](../benchmark/dfhl_pocs/2022-12/APC_exp.sol) |
| O048 | 2022-12-05 | BBOX | BSC | — | P01 | Flash loan moved BBOX price on DEX → profitable swaps (loss unreported). | [PoC](../benchmark/dfhl_pocs/2022-12/BBOX_exp.sol) |
| O049 | 2022-12-10 | Lodestar V0 | Arbitrum | $6,900,000 | P04 | plvGLP price manipulated to 1.83 GLP/plvGLP → borrowed all platform liquidity ($6.9M). | [PoC](../benchmark/dfhl_pocs/2022-12/Lodestar_exp.sol) |
| O050 | 2022-12-10 | MU&MUG | Avalanche | $57,000 | P01 | Flash loan manipulated MU/MUG bond-bank prices → $57K drained. | [PoC](../benchmark/dfhl_pocs/2022-12/MUMUG_exp.sol) |
| O051 | 2022-12-10 | TiFi | BSC | $43,500 | P01 | Flash loan moved TIFIToken price → profitable DEX swaps (~$43.5K). | [PoC](../benchmark/dfhl_pocs/2022-12/TIFI_exp.sol) |
| O052 | 2022-12-12 | BGLD | BSC | $18,000 | P01 | Flash loan inflated BGLD price → profitable PancakeSwap swap (~$18K). | [PoC](../benchmark/dfhl_pocs/2022-12/BGLD_exp.sol) |
| O054 | 2023-01-11 | Roe Finance | Ethereum,Polygon | $80,000 | P01 | Uniswap V2 LP price manipulated via flash loan; no freshness check on oracle. | [PoC](../benchmark/dfhl_pocs/2023-01/RoeFinance_exp.sol) |
| O057 | 2023-03-08 | DKP | BSC | $80,000 | P01 | Oracle relied on USDT-DKP pair ratio; small swaps caused huge price shifts. | [PoC](../benchmark/dfhl_pocs/2023-03/DKP_exp.sol) |
| O060 | 2023-04-28 | 0vix | Polygon | $2,000,000 | P01 | Flash loan manipulated vGSHT/Curve pricing → inflated collateral + liquidation cascade. | [PoC](../benchmark/dfhl_pocs/2023-04/0vix_exp.sol) |
| O061 | 2023-05-12 | LW Token | Binance Smart Chain | $50,000 | P01 | USDT market address manipulated LW price on PancakeSwap LW-BUSD pair. | [PoC](../benchmark/dfhl_pocs/2023-05/LW_exp.sol) |
| O062 | 2023-05-28 | Jimbos Protocol | Arbitrum | $7,500,000 | P01 | Flash loan manipulated JIMBO price; shift/conversion logic lacked slippage protection. | [PoC](../benchmark/dfhl_pocs/2023-05/Jimbo_exp.sol) |
| O063 | 2023-06-27 | Themis Protocol | Arbitrum | $370,000 | P01 | DEX spot price used for BLP valuation; flash-loaned wstETH swaps inflated collateral. | [PoC](../benchmark/dfhl_pocs/2023-06/Themis_exp.sol) |
| O065 | 2023-07-26 | Carson DeFi | BSC | $150,000 | P01 | Flash loan moved prices across connected pools; captured temporary imbalance. | [PoC](../benchmark/dfhl_pocs/2023-07/Carson_exp.sol) |
| O067 | 2023-08-02 | Uwerx | Ethereum | $327,000 | P13 | 1% burn on transfer + skim() created pool imbalance arbitraged for 176 ETH. | [PoC](../benchmark/dfhl_pocs/2023-08/Uwerx_exp.sol) |
| O068 | 2023-08-07 | Cypher | Solana | $1,035,000 | P12 | Flash-loan price inflation + repeated buy/sell at manipulated prices exploited economic model. | — |
| O069 | 2023-08-13 | Zunami Protocol | Ethereum | $2,100,000 | P04 | Donation inflated calcTokenPrice (total_holdings/token_supply), boosted UZD 3.5× before withdrawal. | [PoC](../benchmark/dfhl_pocs/2023-08/Zunami_exp.sol) |
| O072 | 2023-08-29 | EAC | BSC | $6,376 | P01 | DODO X flash loan pumped EAC on PancakeSwap, then sold inflated position. | [PoC](../benchmark/dfhl_pocs/2023-08/EAC_exp.sol) |
| O073 | 2023-10-12 | BlackHole Token | BSC | $1,275,000 | P01 | 22M USDT swapped through pair to inflate token price, then drained protocol. | [PoC](../benchmark/dfhl_pocs/2023-10/BH_exp.sol) |
| O075 | 2023-10-13 | Platypus Finance | Avalanche | $2,200,000 | P01 | Slippage calculations across liquidity pools manipulated with flash loans, drained ~$2.2M. | [PoC](../benchmark/dfhl_pocs/2023-10/Platypus03_exp.sol) |
| O077 | 2023-12-06 | ElephantStatus | BSC | $165,000 | P01 | Flash-loaned BUSD→WBNB manipulation of pool price extracted ~$165K. | [PoC](../benchmark/dfhl_pocs/2023-12/ElephantStatus_exp.sol) |
| O080 | 2024-01-04 | Gamma | Arbitrum | $4,500,000 | P01 | Deposit thresholds too wide (−50%/+100%); flash-loan price swings drained vaults (~$4.5M). | [PoC](../benchmark/dfhl_pocs/2024-01/Gamma_exp.sol) |
| O081 | 2024-01-28 | Goledo | Conflux | $1,700,000 | P01 | 11M CFX flash loan bought 24.6M PPI, inflating price used as collateral to borrow CFX. | — |
| O082 | 2024-02-24 | BlueBerry | Ethereum | $1,340,000 | P01 | Borrowing enabled early; 1 WETH flash loan deposited to manipulate oracle, overborrowed 457 ETH. | [PoC](../benchmark/dfhl_pocs/2024-02/BlueberryProtocol_exp.sol) |
| O083 | 2024-03-05 | WOOFi Swap | Arbitrum | $8,750,000 | P07 | Missing Chainlink fallback in proactive MM; 7.7M WOO flash loan crashed price for ~$8.75M. | [PoC](../benchmark/dfhl_pocs/2024-03/Woofi_exp.sol) |
| O086 | 2024-04-22 | Z123 | BSC | $136,000 | P01 | Flash loan manipulated Z123 trading pair price for ~$136K extraction. | [PoC](../benchmark/dfhl_pocs/2024-04/Z123_exp.sol) |
| O087 | 2024-05-07 | SATURN | BNB | $9,000 | P01 | Transfer logic called sync before processing incoming tokens; flash loan manipulated reserves. | [PoC](../benchmark/dfhl_pocs/2024-05/SATURN_exp.sol) |
| O089 | 2024-06-10 | UwU Lend | Ethereum | $20,000,000 | P01 | $3.8B flash loans corrupted 5 of 11 USDe price sources via Curve pools; ~$20M drained. | [PoC](../benchmark/dfhl_pocs/2024-06/UwuLend_First_exp.sol) |
| O092 | 2024-07-21 | UtopiaSphere | BSC | $521,000 | P01 | swapBurn mechanism + flash loans manipulated UPS price and drained PancakeSwap pair. | — |
| O094 | 2024-09-10 | Caterpillar Coin | BSC | $1,400,000 | P11 | Repeated add/remove liquidity earned rewards at inflated CUT price; ~$1.4M drained. | [PoC](../benchmark/dfhl_pocs/2024-09/Caterpillar_Coin_CUT_exp.sol) |
| O101 | 2024-11-16 | Polter Finance | Fantom | $8,700,000 | P01 | 1.4M BOO flash loan collapsed SpookySwap; oracle valued BOO at $1.37T → massive loans. | [PoC](../benchmark/dfhl_pocs/2024-11/PolterFinance_exploit.sol) |
| O103 | 2025-02-01 | Sirio Finance | Hedera | $2,000,000 | P01 | Flash-loan oracle manipulation; public technical details limited (~$2M). | — |
| O107 | 2025-04-18 | Numa | Arbitrum | $506,000 | P01 | cNuma collateral valuation lacked spot-manipulation protection; flash-minted nuBTC distorted prices. | — |
| O116 | 2025-09-18 | New Gold Protocol | BSC | $1,900,000 | P01 | Single Uniswap pair spot price flash-manipulated; transaction limits bypassed, $1.9M drained. | [PoC](../benchmark/dfhl_pocs/2025-09/NGP_exp.sol) |
| O118 | 2025-11-04 | Moonwell Lending | Base,Optimism | $1,000,000 | P07 | Chainlink wrstETH mispriced at ~$5.8M; flash-loan borrows against false collateral. | [PoC](../benchmark/dfhl_pocs/2025-11/Moonwell_exp.sol) |
| O121 | 2026-01-20 | Makina | Ethereum | $4,200,000 | P08 | Permissionless oracle update + synchronous Curve spot + pre-approved Weiroll paths; $4.2M. | [PoC](../benchmark/dfhl_pocs/2026-01/makina_exp.sol) |
| O130 | 2026-03-31 | WhaleBit | Polygon | $10,500 | P11 | Same-tx flash dump of CES into Algebra pool depressed spot, inflating staking redemption payouts. | [PoC](../benchmark/dfhl_pocs/2026-03/WhalebitOracleManipulation_exp.sol) |
| O132 | 2026-04-05 | Denaria vAMM | Linea | $165,618 | P09 | Flash-loan one-sided liquidity skewed vAMM ratio, oversized PnL without manipulation guard. | [PoC](../benchmark/dfhl_pocs/2026-04/PerpPair_exp.sol) |
| O136 | 2026-05-12 | BoostHook | Ethereum | $187,000 | P12 | UniV4 ETH/PERP pool manipulated; leveraged longs opened then reversed; MAX_LIQS_PER_BLOCK left bad debt. | — |
| O137 | 2026-05-12 | IEXCBP | BNB Chain | $97,000 | P11 | Pancake live spot used to value USD rewards; recycled flash capital via helper accounts drained rewards. | — |
| O139 | 2026-05-19 | ElevateFi | Polygon | $16,000 | P01 | Uniswap V2 spot pump made staking record $2.5M principal for 713 EFI, repeated 100×. | [PoC](../benchmark/dfhl_pocs/2026-05/ElevateFi_exp.sol) |
| O141 | 2026-06-19 | JB | BSC | $50,000 | P01 | Burn/sync helpers repeatedly skewed Pancake reserves; arbitraged USDT out (~$50K). | [PoC](../benchmark/dfhl_pocs/2026-06/JB_exp.sol) |
| O142 | 2026-06-24 | DLMC | BSC | $222,600 | P11 | Flash-loan price manipulation inflated referral rewards redeemed at inflated rate. | [PoC](../benchmark/dfhl_pocs/2026-06/DLMC_exp.sol) |
| O143 | 2026-06-30 | Edel | Ethereum | $403,000 | P07 | wGOOGLx exchange rate / missing oracle fallback inflated xStock collateral ~7,700%. | [PoC](../benchmark/dfhl_pocs/2026-07/edel-xstock_exp.sol) |
| O148 | 2026-08-02 | LOOPSDAO | BSC | $693,500 | P01 | Donate-and-sync inflated Pancake LPD/USDC price, raising interest owed paid by burning LP. | — |
| O151 | 2026-08-15 | Fox Market | BSC | $120,000 | P01 | FOX spot snapshot read before same-tx pool move; bond minted at stale pre-swap price. | — |
| O152 | 2026-08-23 | Arrakis V1 | Ethereum | $7,100 | P02 | Vault valued V3 position via slot0 during mint/burn, no TWAP; 2.94 WETH profit. | [PoC](../benchmark/dfhl_pocs/2026-08/ArrakisGUNI_exp.sol) |
| O157 | 2026-08-31 | Float Protocol | Ethereum | $28,000 | P02 | Uniswap V3 slot0 manipulated; hypervisor currentTick()/getTotalAmounts() mispriced shares. | [PoC](../benchmark/dfhl_pocs/2026-08/FloatProtocol_exp.sol) |
| O158 | 2026-09-05 | Secured Finance Lending | Ethereum | $104,000 | P09 | getMarketUnitPrice from same-block order fills self-traded on both sides to inflate collateral. | [PoC](../benchmark/dfhl_pocs/2026-09/SecuredFi_exp.sol) |
| O159 | 2026-09-09 | BeatXswap | BSC | $77,512 | P02 | V3 slot0 sole BTX price; flash dump manipulated LP mint contributions, drained BTX. | [PoC](../benchmark/dfhl_pocs/2026-09/BeatXswap_exp.sol) |
| O160 | 2026-09-16 | Flamincome | Ethereum | $595,000 | P04 | Strategy NAV = Convex-staked Curve LP balanceOf × spot virtual price; donation/stake inflated share price. | [PoC](../benchmark/dfhl_pocs/2026-09/Flamincome_exp.sol) |
| O165 | 2026-12-11 | Hylo Protocol | Solana | $5,190,000 | P04 | Live vs stored hyloSOL exchange-rate discrepancy (~13%) exploited across 11 flash-loan rounds. | — |
| O166 | 2026-12-15 | YYDS | BSC | $69,121.66 | P01 | Proxy traded from pool reserves with no reference price; flash loan skewed YYDS/USDT. | [PoC](../benchmark/dfhl_pocs/2026-12/YYDS_exp.sol) |

## Additional flash-loan evidence in PoC code (24)

| ID | Date | Protocol | Primary | Mechanism | PoC |
|---|---|---|---|---|---|
| O025 | 2021-11-23 | Ploutoz | P01 | DOP token price manipulated on BSC and used as collateral to borrow CAKE/ETH/BTCB. | [PoC](../benchmark/dfhl_pocs/2021-11/Ploutoz_exp.sol) |
| O040 | 2022-09-06 | Nereus Finance | P03 | New collateral listed without TWAP protection; Trader Joe + Curve prices manipulated. | [PoC](../benchmark/dfhl_pocs/2022-09/NXUSD_exp.sol) |
| O053 | 2022-12-13 | ElasticSwap | P13 | addLiquidity used constant-K accounting while removeLiquidity used pool balance; drained $854K. | [PoC](../benchmark/dfhl_pocs/2022-12/ElasticSwap_exp.sol) |
| O058 | 2023-03-17 | ParaSpace Lending V1 | P01 | AutoCompoundApe price manipulation allowed borrowing with insufficient BAYC collateral. | [PoC](../benchmark/dfhl_pocs/2023-03/Paraspace_exp_2.sol) |
| O059 | 2023-04-13 | Yearn Finance | P07 | Oracle pointed at Fulcrum USDC instead of USDT → minted 1.2 quadrillion yUSDT. | [PoC](../benchmark/dfhl_pocs/2023-04/YearnFinance_exp.sol) |
| O064 | 2023-07-22 | Conic Finance | P05 | Read-only reentrancy in CurveLPOracleV2 manipulated LP price during pool callback. | [PoC](../benchmark/dfhl_pocs/2023-07/Conic_exp.sol) |
| O066 | 2023-08-01 | Neutra Finance | P13 | Two LP tokens sharing CMLT-LP name mapped to wrong pools; price differential exploited. | [PoC](../benchmark/dfhl_pocs/2023-08/NeutraFinance_exp.sol) |
| O071 | 2023-08-27 | Balancer V2 | P04 | ERC4626 linear-pool token rate manipulated to drain boosted pool liquidity. | [PoC](../benchmark/dfhl_pocs/2023-08/Balancer_exp.sol) |
| O074 | 2023-10-13 | Beluga | P01 | Pool balance manipulation across AMM drained ~$175K. | [PoC](../benchmark/dfhl_pocs/2023-10/BelugaDex_exp.sol) |
| O076 | 2023-10-18 | MicDao | P13 | Attacker burned tokens to shrink total supply, inflating price, then sold. | [PoC](../benchmark/dfhl_pocs/2023-10/MicDao_exp.sol) |
| O084 | 2024-03-25 | ZongZiFa | P11 | Inflated token price to exploit invitation-reward mechanism (~391 WBNB). | [PoC](../benchmark/dfhl_pocs/2024-03/ZongZi_exp.sol) |
| O088 | 2024-06-07 | SteamSwap | P13 | Reserve balance calculation flaw manipulated STM pools (~$105K). | [PoC](../benchmark/dfhl_pocs/2024-06/SteamSwap_exp.sol) |
| O090 | 2024-06-13 | UwU Lend | P13 | Second exploit reused stolen sUSDe collateral because market wasn't frozen / permissions not revoked. | [PoC](../benchmark/dfhl_pocs/2024-06/UwuLend_Second_exp.sol) |
| O093 | 2024-08-16 | Zenterest | P06 | Price feed stale for 570 days (MPH at ~9.4e14) → excessive borrows. | [PoC](../benchmark/dfhl_pocs/2024-08/Zenterest_exp.sol) |
| O095 | 2024-10-01 | FireToken | P01 | Auto-burn on pair transfers changed reserves, letting attacker swap FireTokens for overpriced ETH. | [PoC](../benchmark/dfhl_pocs/2024-10/FireToken_exp.sol) |
| O096 | 2024-10-14 | LeadBlock's Morpho Blue Market | P07 | PAXG/USDC oracle SCALE_FACTOR off by 10^12 → $350 deposit withdrew ~$250K. | [PoC](../benchmark/dfhl_pocs/2024-10/MorphoBlue_exp.sol) |
| O100 | 2024-11-14 | vETH | P01 | Manipulable price dependency / oracle allowed value extraction (~$447K). | [PoC](../benchmark/dfhl_pocs/2024-11/vETH_exp.sol) |
| O119 | 2025-11-10 | DRLVaultV3 | P01 | Uniswap spot manipulation forced vault swapToWETH to buy at inflated price. | [PoC](../benchmark/dfhl_pocs/2025-11/DRLVaultV3_exp.sol) |
| O122 | 2026-02-15 | Moonwell Lending | P07 | cbETH oracle missing exchange-rate multiply ($1.12 vs ~$2,200) → abnormal liquidations/borrows. | [PoC](../benchmark/dfhl_pocs/2026-02/Moonwell_exp.sol) |
| O134 | 2026-04-27 | Singularity Finance | P07 | Misconfigured oracle price validation let DEX pair manipulation inflate collateral. | [PoC](../benchmark/dfhl_pocs/2026-04/SingularityDynaVault_exp.sol) |
| O135 | 2026-05-01 | Sharwa.Finance | P01 | Incorrect oracle price data exploited to extract value (~$32.85K). | [PoC](../benchmark/dfhl_pocs/2026-05/SharwaMarginTrading_exp.sol) |
| O138 | 2026-05-17 | SEA Token | P01 | Suspected price/liquidity manipulation on Arbitrum (~$153K; mechanism partly unconfirmed). | [PoC](../benchmark/dfhl_pocs/2026-05/SEAToken_exp.sol) |
| O140 | 2026-05-31 | AROS | P01 | Suspected oracle/liquidity manipulation drained AROS/USDT PancakeSwap pair (~$295K). | [PoC](../benchmark/dfhl_pocs/2026-05/AROS_exp.sol) |
| O149 | 2026-08-02 | MOKE | P01 | Suspected liquidity-pool manipulation (~$907K); reproduction uses Moolah/Venus flash loans. | [PoC](../benchmark/dfhl_pocs/2026-10/MOKE_exp.sol) |

## Unconfirmed — no direct flash-loan evidence (65)

Not ruled out; these cases may still be atomic flash-loan attacks in reality. Check
manually before excluding them.

| ID | Date | Protocol | Primary | Mechanism | PoC |
|---|---|---|---|---|---|
| O001 | 2019-06-25 | Synthetix v1+v2 | P07 | KRW feed reported 1000× high after API redundancy outage → bot exploited mispriced sETH. | — |
| O003 | 2020-02-18 | Ooki | P01 | Multi-protocol (Kyber/Uniswap/dYdX/Compound) sUSD price manipulation + front-run liquidations. | — |
| O004 | 2020-03-12 | MakerDAO | P06 | Oracle stalled in the 43% ETH crash → zero-DAI liquidation auctions left bad debt. | — |
| O005 | 2020-09-28 | Eminence | P01 | Bonding-curve price inflated by burning EMN for eAAVE, then withdrawn at manipulated price. | — |
| O014 | 2021-05-18 | Venus Protocol | P10 | XVS spot pumped $70→$143 on thin venues → inflated collateral, borrowed BTC/ETH; bad debt. | — |
| O017 | 2021-08-08 | Zerogoki | P08 | Price payload carried legitimate signatures but attacker-crafted swap amounts bypassed validation. | — |
| O020 | 2021-09-21 | Vee Finance | P01 | Fake Pangolin pairs + manipulative trades distorted single oracle source; $34M drained. | — |
| O022 | 2021-10-23 | Alpha Homora | P01 | MEV sandwich on Uniswap V2 addLiquidity exploited implicit assumptions / slippage bypass. | — |
| O024 | 2021-11-03 | Vesper Finance | P02 | Uniswap V3 oracle lacked bounds checks → returned infinite VUSD price; unlimited collateral. | — |
| O026 | 2021-11-28 | Visor Finance | P02 | Uniswap V3 OHM-ETH pool price moved; steep liquidity gradient let attacker manipulate LP management. | [PoC](../benchmark/dfhl_pocs/2021-12/Visor_exp.sol) |
| O027 | 2022-01-15 | Float Protocol | P02 | Thin FLOAT/USDC V3 pool + fake position marked FLOAT at trillions USDC → infinite collateral. | — |
| O029 | 2022-04-02 | Inverse Finance Frontier | P01 | ETH injected into SushiSwap INV/ETH inflated Keep3r feed → borrowed $15.6M against INV. | — |
| O032 | 2022-05-12 | Venus Protocol | P06 | Chainlink LUNA frozen with hardcoded $0.10 floor → bought cheap LUNA, borrowed at $0.10. | — |
| O033 | 2022-05-13 | Blizz Finance | P06 | Chainlink LUNA froze at $0.10 during Terra collapse → over-borrowed against inflated LUNA. | — |
| O034 | 2022-05-29 | Anchor | P06 | LUNC oracle frozen at $0.10 minimum → bLUNA collateral inflated, borrowed 40M UST. | — |
| O042 | 2022-10-11 | Mango Markets V3 | P10 | $5M MANGO perp/spot pump created $423M collateral on thin market → borrowed $110M+. | — |
| O043 | 2022-10-18 | Moola Market | P10 | Low-liquidity MOO oracle inflated collateral → borrowed and drained $8.4M. | — |
| O045 | 2022-11-02 | Save | P01 | USDH on Saber pushed to ~$15; attacker locked Saber account to block arbitrage, bad debt on Solend. | — |
| O046 | 2022-11-06 | Pando Rings | P04 | sBTC-WBTC LP token value inflated in oracle → borrowed against inflated collateral. | — |
| O055 | 2023-02-01 | BonqDAO | P08 | Staked 10 TRB as Tellor reporter, posted arbitrary wALBT price; minted BEUR and liquidated troves. | [PoC](../benchmark/dfhl_pocs/2023-02/BonqDAO_exp.sol) |
| O056 | 2023-03-07 | Tender Finance | P07 | Misconfigured GMX oracle let attacker borrow against 1 GMX (~$70) collateral. | — |
| O070 | 2023-08-19 | Harbor Protocol | P10 | Low-liquidity cSwap prices for stOSMO/LUNA/WMATIC manipulated → borrowed CMST. | — |
| O078 | 2023-12-11 | Venus Protocol | P07 | Binance Oracle fed snBNB at $77B → thin-liquidity buys + unintended liquidations. | — |
| O079 | 2023-12-27 | Levana Perps | P06 | Pyth price staleness + Osmosis fee market allowed profitable stale-price trades. | — |
| O085 | 2024-04-12 | Zest | P13 | Repeated collateral entries inflated perceived collateral value; borrowed 322K STX. | — |
| O091 | 2024-07-19 | Rho Markets | P08 | Private key compromise → oracle contract ownership transferred, price feeds manipulated. | — |
| O097 | 2024-10-24 | Cryptobottle | P13 | Balance checks disabled after callback allowed arbitrary swaps / NAS price manipulation. | — |
| O098 | 2024-10-30 | Shoebill Finance | P07 | Oracle misconfiguration while adding solvBTC let attacker borrow with minimal collateral. | — |
| O099 | 2024-11-10 | BGM | P01 | Granted spot-price reliance enabled manipulation and >$450K extraction. | — |
| O102 | 2024-12-18 | HarryPotterObamaSonic10Inu | P01 | Pool reserve / price function manipulation drained 84.7 ETH. | — |
| O104 | 2025-03-20 | BBXToken | P01 | Burn-to-dead + sync on transfers manipulated PancakeSwap reserves. | [PoC](../benchmark/dfhl_pocs/2025-03/BBXToken_exp.sol) |
| O105 | 2025-03-27 | Vicuna Lending | P01 | Oracle manipulation drained S Market and Stablecoin Market (~$700K). | — |
| O106 | 2025-04-14 | KiloEx | P06 | ETH/USD oracle lacked freshness and rate limits; opened low, closed high (~$7.5M). | — |
| O108 | 2025-04-24 | ACB | P11 | Spot-price oracle manipulation inflated staking reward calculations. | — |
| O109 | 2025-04-26 | Loopscale | P04 | Manipulated RateX PT token pricing enabled undercollateralized loans (~$5.8M). | — |
| O110 | 2025-04-26 | Term Finance | P07 | Decimal precision mismatch in tETH oracle triggered wrongful liquidations (~918 ETH). | — |
| O111 | 2025-05-16 | Demex | P04 | Donation to deprecated fsGLP/dGLP vault inflated GLP rate used as collateral. | — |
| O112 | 2025-05-26 | Dexodus Finance | P06 | Stale but valid Chainlink report allowed 100× long open/close same tx (~$291K). | — |
| O113 | 2025-06-15 | FixedTokenBSwap | P13 | Attacker-supplied path + fake token transferFrom bypassed price check. | [PoC](../benchmark/dfhl_pocs/2025-06/FixedTokenBSwap_exp.sol) |
| O114 | 2025-07-08 | Peapods Finance | P07 | WETH/aspLONGsUSDe price misconfigured in user-created pod → ~$207K. | — |
| O115 | 2025-08-12 | Odin.Fun | P09 | Worthless-token deposits + self-trading inflated internal AMM value (no external oracle). | — |
| O117 | 2025-10-15 | Typus Perp | P08 | update_v2 lacked assertion/access control → attacker set arbitrary pair prices. | — |
| O120 | 2025-12-26 | FilDA | P04 | Glide LP price oracle manipulated on Elastos; drained ELA/USDC. | — |
| O123 | 2026-02-19 | Velar Perps | P09 | Predictable BTC/MUSD oracle update timing exploited via systematic trading (~$401K). | — |
| O124 | 2026-02-22 | Blend Pools V2 | P10 | Thin USTRY market pumped $1.06→$106.74; lacked liquidity checks/anomaly detection ($10.97M). | — |
| O125 | 2026-02-26 | Ploutos Money | P07 | BTC/USD feed used for USDC (~10^12× discrepancy) → borrowed 187 ETH for 8 USDC. | — |
| O126 | 2026-03-12 | Aave V3 | P07 | CAPO snapshot wstETH 1.1939 vs 1.228 → liquidated 34 healthy E-Mode positions (~$862K). | — |
| O127 | 2026-03-22 | Cyrus Finance | P02 | Live Pancake V3 spot in withdrawal logic, no TWAP; $5M drained. | — |
| O128 | 2026-03-26 | TUR Staking | P11 | Thin TUR-NOBEL pool spot inflated reward calculations via referral account (~$133K). | — |
| O129 | 2026-03-31 | LML/USDT staking protocol | P11 | Bought nearly all LML, burned tokens, manipulated TWAP, claimed inflated staking rewards. | — |
| O131 | 2026-04-03 | Silo V2 | P07 | Immutable oracle priced wstUSR at 1.133 vs market 0.12 + missing share-mint accounting. | — |
| O133 | 2026-04-16 | Rhea Lend | P01 | Attacker deployed fake tokens + 8 Ref pools; oracle accepted attacker-created pool prices. | — |
| O144 | 2026-07-11 | Bonzo Lend | P10 | 250 SAUCE (~$5) collateral; fabricated Supra price inflated 12 orders → borrowed 6.63M USDC + WHBAR. | — |
| O145 | 2026-07-15 | Cascade Liquidity Strategy | P01 | Oracle price feed manipulation affected perp vault deposit/withdraw logic (~$1.34M). | — |
| O146 | 2026-07-21 | 42DAO | P07 | Spotter accepted fake low BTCB price; no drawdown limits/floors triggered healthy vault liquidations. | — |
| O147 | 2026-07-23 | Solido Cash | P06 | Stale SOLID feed fell back to ~par 0.999 vs 22.2 SUPRA → minted unbacked CASH. | — |
| O150 | 2026-08-14 | Bodega Market | P13 | Unknown root cause involving M-EVIL_ORACLE token; mechanism undisclosed ($3.6K). | — |
| O153 | 2026-08-27 | Moonwell Lending | P10 | Illiquid MAMO spot inflated; borrowed cbBTC/ETH/USDC/wstETH (~$8.7M). | — |
| O154 | 2026-08-28 | Virtue | P08 | Replaced Switchboard guardian keys (all 14), set arbitrary IOTA price; minted VUSD + liquidated. | — |
| O155 | 2026-08-29 | Full Sail | P08 | Compromised Switchboard oracle data on Sui bypassed cross-check safeguards. | — |
| O156 | 2026-08-30 | Weft V2 | P07 | Default PriceFeed valued HUG ~10M× high; re-enabled instant collateral path let attacker borrow. | — |
| O161 | 2026-09-17 | Nostra Money Market | P10 | Illiquid NSTR spot reached Pragma oracle (2 sources), inflated collateral → borrowed $3.5M. | — |
| O162 | 2026-10-10 | Papertrade | P09 | Hyperliquid order-book BBO midpoint without TWAP/deviation settled leveraged PnL; $1.28M. | — |
| O163 | 2026-11-17 | Hegic | P09 | Off-chain pricing module supplied wrong prices → mispriced ETH puts paid >$1M. | — |
| O164 | 2026-12-08 | Astroport | P03 | Deposits/withdrawals injected artificial price observations into CL pool oracle; LP losses. | — |
