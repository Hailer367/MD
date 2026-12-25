#!/usr/bin/env python3
"""Tag oracle-manipulation cases with attack patterns, add a one-line mechanism
for every case, score flash-loan evidence, and rebuild the markdown case library.

This script lives in reference/scripts; paths below are relative to reference/.
Pattern-card links in generated markdown point to ../../blind/patterns/.

Reads:  data/oracle_cases.json (from scripts/match_benchmark.py)
Writes: data/oracle_cases_tagged.json
        cases/index.md
        cases/case-notes.md
        cases/flash-loan-cases.md
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Flash-loan evidence levels used across cases, index, and benchmark manifest.
FLASH_DESC_RE = re.compile(
    r"flash[\s-]?(?:loan|loans|mint|borrow|swap|liquidity|funded)|flashloan|"
    r"flash-borrow|flash swap|flash-swap",
    re.I,
)
FLASH_POC_RE = re.compile(
    r"flash[\s_-]?loans?|flashLoan\w*|flashloan\w*|flash_loan\w*|executeOperation|"
    r"onFlashLoan|receiveFlashLoan|onMoolahFlashLoan|uniswapV2Call|pancakeCall|"
    r"pancakeV3FlashCallback|uniswapV3FlashCallback|flashSwap|flashBorrow|"
    r"IERC3156|IFlashLoan|IFlashBorrower|DssFlash",
    re.I,
)


def flash_loan_evidence(c):
    if FLASH_DESC_RE.search(c.get("description") or ""):
        return "explicit"
    p = c.get("poc_local")
    if p:
        fp = os.path.join(ROOT, p)
        if os.path.exists(fp):
            try:
                src = open(fp, encoding="utf-8", errors="replace").read()
                if FLASH_POC_RE.search(src):
                    return "poc_evidence"
            except OSError:
                pass
    return "unconfirmed"

PATTERNS = {
    "P01": ("AMM Spot Reserve Price", "P01-amm-spot-price.md"),
    "P02": ("Concentrated-Liquidity slot0 / Tick", "P02-concentrated-liquidity-slot0.md"),
    "P03": ("TWAP Construction Flaws", "P03-twap-flaws.md"),
    "P04": ("Share / Receipt / NAV / Conversion-Rate Valuation & Donation", "P04-share-receipt-valuation.md"),
    "P05": ("Read-Only Reentrancy in Price Paths", "P05-readonly-reentrancy.md"),
    "P06": ("Stale / Frozen Oracle & Freshness", "P06-stale-frozen-oracle.md"),
    "P07": ("Oracle Misconfiguration", "P07-oracle-misconfiguration.md"),
    "P08": ("Oracle Update Authority / Signer", "P08-oracle-update-authority.md"),
    "P09": ("Off-Chain / Order-Book / Internal AMM", "P09-offchain-orderbook-internal-amm.md"),
    "P10": ("Thin-Liquidity / Few-Source Oracle", "P10-thin-liquidity-single-source.md"),
    "P11": ("Reward / Payout / Interest Consumer", "P11-reward-payout-consumer.md"),
    "P12": ("Perp / Options / Liquidation Settlement", "P12-perp-options-settlement.md"),
    "P13": ("Price-Consumer Accounting Edge Case", "P13-price-consumer-accounting.md"),
}

# Curated primary pattern for all 166 cases (read from every DeFiLlama description).
PRIMARY = {
"O001":"P07","O002":"P01","O003":"P01","O004":"P06","O005":"P01","O006":"P04","O007":"P01","O008":"P01",
"O009":"P04","O010":"P04","O011":"P01","O012":"P01","O013":"P01","O014":"P10","O015":"P01","O016":"P01",
"O017":"P08","O018":"P11","O019":"P01","O020":"P01","O021":"P01","O022":"P01","O023":"P04","O024":"P02",
"O025":"P01","O026":"P02","O027":"P02","O028":"P01","O029":"P01","O030":"P01","O031":"P01","O032":"P06",
"O033":"P06","O034":"P06","O035":"P04","O036":"P01","O037":"P01","O038":"P01","O039":"P11","O040":"P03",
"O041":"P01","O042":"P10","O043":"P10","O044":"P05","O045":"P01","O046":"P04","O047":"P01","O048":"P01",
"O049":"P04","O050":"P01","O051":"P01","O052":"P01","O053":"P13","O054":"P01","O055":"P08","O056":"P07",
"O057":"P01","O058":"P01","O059":"P07","O060":"P01","O061":"P01","O062":"P01","O063":"P01","O064":"P05",
"O065":"P01","O066":"P13","O067":"P13","O068":"P12","O069":"P04","O070":"P10","O071":"P04","O072":"P01",
"O073":"P01","O074":"P01","O075":"P01","O076":"P13","O077":"P01","O078":"P07","O079":"P06","O080":"P01",
"O081":"P01","O082":"P01","O083":"P07","O084":"P11","O085":"P13","O086":"P01","O087":"P01","O088":"P13",
"O089":"P01","O090":"P13","O091":"P08","O092":"P01","O093":"P06","O094":"P11","O095":"P01","O096":"P07",
"O097":"P13","O098":"P07","O099":"P01","O100":"P01","O101":"P01","O102":"P01","O103":"P01","O104":"P01",
"O105":"P01","O106":"P06","O107":"P01","O108":"P11","O109":"P04","O110":"P07","O111":"P04","O112":"P06",
"O113":"P13","O114":"P07","O115":"P09","O116":"P01","O117":"P08","O118":"P07","O119":"P01","O120":"P04",
"O121":"P08","O122":"P07","O123":"P09","O124":"P10","O125":"P07","O126":"P07","O127":"P02","O128":"P11",
"O129":"P11","O130":"P11","O131":"P07","O132":"P09","O133":"P01","O134":"P07","O135":"P01","O136":"P12",
"O137":"P11","O138":"P01","O139":"P01","O140":"P01","O141":"P01","O142":"P11","O143":"P07","O144":"P10",
"O145":"P01","O146":"P07","O147":"P06","O148":"P01","O149":"P01","O150":"P13","O151":"P01","O152":"P02",
"O153":"P10","O154":"P08","O155":"P08","O156":"P07","O157":"P02","O158":"P09","O159":"P02","O160":"P04",
"O161":"P10","O162":"P09","O163":"P09","O164":"P03","O165":"P04","O166":"P01",
}

# Cross-tags for notable secondary mechanics.
TAGS = {
"O006":["P01"],"O007":["P04"],"O009":["P01"],"O010":["P01"],"O012":["P12"],"O014":["P01"],
"O018":["P01"],"O021":["P04"],"O023":["P01"],"O024":["P07"],"O027":["P04"],"O028":["P12"],
"O029":["P04"],"O031":["P12"],"O035":["P01"],"O039":["P01"],"O040":["P01"],"O042":["P12"],
"O044":["P04"],"O045":["P10"],"O046":["P01"],"O049":["P01"],"O053":["P04"],"O054":["P06"],
"O058":["P02"],"O060":["P04"],"O062":["P04"],"O063":["P04"],"O064":["P04"],"O066":["P04"],
"O067":["P01"],"O068":["P09"],"O070":["P01"],"O071":["P01"],"O076":["P01"],"O079":["P12"],
"O080":["P04"],"O083":["P01"],"O084":["P01"],"O089":["P04"],"O090":["P01","P04"],
"O093":["P07"],"O094":["P01"],"O101":["P10"],"O106":["P12"],"O107":["P04"],"O109":["P07"],
"O111":["P01"],"O112":["P12"],"O115":["P01"],"O119":["P02"],"O121":["P01"],
"O123":["P06"],"O124":["P01"],"O127":["P01"],"O129":["P03"],"O130":["P01"],"O131":["P04"],
"O132":["P12"],"O134":["P01"],"O136":["P01"],"O139":["P11"],"O142":["P01"],"O143":["P01"],
"O144":["P08"],"O145":["P12"],"O146":["P06"],"O148":["P11"],"O151":["P13"],"O152":["P04"],
"O153":["P01"],"O156":["P04"],"O157":["P04"],"O158":["P13"],"O159":["P01"],"O160":["P01"],
"O161":["P01"],"O162":["P12"],"O163":["P07"],"O165":["P01"],"O166":["P13"],
}

# One-line mechanism note for every case (source/trigger -> consumer), derived from the
# DeFiLlama description and, where available, the DeFiHackLabs reproduction.
NOTE = {
"O001":"KRW feed reported 1000× high after API redundancy outage → bot exploited mispriced sETH.",
"O002":"Flash loans + multi-exchange trades manipulated wrapped BTC price; oracle lacked source diversity.",
"O003":"Multi-protocol (Kyber/Uniswap/dYdX/Compound) sUSD price manipulation + front-run liquidations.",
"O004":"Oracle stalled in the 43% ETH crash → zero-DAI liquidation auctions left bad debt.",
"O005":"Bonding-curve price inflated by burning EMN for eAAVE, then withdrawn at manipulated price.",
"O006":"Curve y-pool imbalance depressed fToken valuation; minted at low value, redeemed at normal ~30×.",
"O007":"Two-stage flash loan skewed Curve stablecoin exchange rates used by MultiStablesVault.",
"O008":"Uniswap Cheese price pumped → inflated LP collateral → borrowed all stables.",
"O009":"Uniswap DAI/WETH spot prices inflated LP collateral value → borrowed $7.76M.",
"O010":"Flash loans manipulated vault exchange rate; deposited at manipulated rate without slippage protection.",
"O011":"Flash-loan oracle price manipulation drained >$1.5M (few public details).",
"O012":"USDC/DEI oracle manipulated by flash loan → incorrect liquidations due to weak price checks.",
"O013":"Kyber oracle manipulated → minted xSNXa at wrong price; xBNTa mint accepted any token.",
"O014":"XVS spot pumped $70→$143 on thin venues → inflated collateral, borrowed BTC/ETH; bad debt.",
"O015":"PancakeSwap USDT/BNB and BUNNY/BNB rates inflated → over-minted BUNNY, drained WBNB.",
"O016":"Fake AAA/BBB token pair created to manipulate pool prices and extract 229.84 ETH.",
"O017":"Price payload carried legitimate signatures but attacker-crafted swap amounts bypassed validation.",
"O018":"Injected CAKE inflated performanceFee parameter → mintFor minted excessive PINK.",
"O019":"SNX price pushed down with flash loan + access-control flaw in callFunction → bought SNX cheap.",
"O020":"Fake Pangolin pairs + manipulative trades distorted single oracle source; $34M drained.",
"O021":"Flash loans knocked DEFI5/CC10 pool balances out of equilibrium; component prices distorted.",
"O022":"MEV sandwich on Uniswap V2 addLiquidity exploited implicit assumptions / slippage bypass.",
"O023":"yUSD price inflated via vault accounting + Curve/Aave composability; minted unbacked yUSD collateral.",
"O024":"Uniswap V3 oracle lacked bounds checks → returned infinite VUSD price; unlimited collateral.",
"O025":"DOP token price manipulated on BSC and used as collateral to borrow CAKE/ETH/BTCB.",
"O026":"Uniswap V3 OHM-ETH pool price moved; steep liquidity gradient let attacker manipulate LP management.",
"O027":"Thin FLOAT/USDC V3 pool + fake position marked FLOAT at trillions USDC → infinite collateral.",
"O028":"Flash loan moved Solidly/Spirit prices; Muon oracle reported inflated prices → liquidation cascade.",
"O029":"ETH injected into SushiSwap INV/ETH inflated Keep3r feed → borrowed $15.6M against INV.",
"O030":"Flash loan manipulated ELEPHANT price + weak flash-loan guards in TRUNK redemption.",
"O031":"$143M flash loan skewed Solidly DEI/USDC pool, inflating DEI oracle → overborrow.",
"O032":"Chainlink LUNA frozen with hardcoded $0.10 floor → bought cheap LUNA, borrowed at $0.10.",
"O033":"Chainlink LUNA froze at $0.10 during Terra collapse → over-borrowed against inflated LUNA.",
"O034":"LUNC oracle frozen at $0.10 minimum → bLUNA collateral inflated, borrowed 40M UST.",
"O035":"Flash-borrowed wBTC → Curve tricrypto → yvcrv3crypto LP price inflated; borrowed DOLA.",
"O036":"Flash loan artificially manipulated asset prices for profit (~$128K; limited public detail).",
"O037":"Borrowed BUSD, pumped SpaceGodzilla on PancakeSwap, sold back for 25,378 BUSD profit.",
"O038":"Flash loan from Solend manipulated ANA oracle → minted ANA cheaply, swapped for USDT.",
"O039":"Reward calculation used live USDT/EGD PancakeSwap ratio; flash pump inflated EGD rewards.",
"O040":"New collateral listed without TWAP protection; Trader Joe + Curve prices manipulated.",
"O041":"Repeated thisAtoB swaps manipulated pool price for profit (~$290K).",
"O042":"$5M MANGO perp/spot pump created $423M collateral on thin market → borrowed $110M+.",
"O043":"Low-liquidity MOO oracle inflated collateral → borrowed and drained $8.4M.",
"O044":"Read-only reentrancy in Curve LP oracle allowed inflated collateral valuation on Market XYZ.",
"O045":"USDH on Saber pushed to ~$15; attacker locked Saber account to block arbitrage, bad debt on Solend.",
"O046":"sBTC-WBTC LP token value inflated in oracle → borrowed against inflated collateral.",
"O047":"Flash loan inflated APC token price → profitable swaps (~$6K).",
"O048":"Flash loan moved BBOX price on DEX → profitable swaps (loss unreported).",
"O049":"plvGLP price manipulated to 1.83 GLP/plvGLP → borrowed all platform liquidity ($6.9M).",
"O050":"Flash loan manipulated MU/MUG bond-bank prices → $57K drained.",
"O051":"Flash loan moved TIFIToken price → profitable DEX swaps (~$43.5K).",
"O052":"Flash loan inflated BGLD price → profitable PancakeSwap swap (~$18K).",
"O053":"addLiquidity used constant-K accounting while removeLiquidity used pool balance; drained $854K.",
"O054":"Uniswap V2 LP price manipulated via flash loan; no freshness check on oracle.",
"O055":"Staked 10 TRB as Tellor reporter, posted arbitrary wALBT price; minted BEUR and liquidated troves.",
"O056":"Misconfigured GMX oracle let attacker borrow against 1 GMX (~$70) collateral.",
"O057":"Oracle relied on USDT-DKP pair ratio; small swaps caused huge price shifts.",
"O058":"AutoCompoundApe price manipulation allowed borrowing with insufficient BAYC collateral.",
"O059":"Oracle pointed at Fulcrum USDC instead of USDT → minted 1.2 quadrillion yUSDT.",
"O060":"Flash loan manipulated vGSHT/Curve pricing → inflated collateral + liquidation cascade.",
"O061":"USDT market address manipulated LW price on PancakeSwap LW-BUSD pair.",
"O062":"Flash loan manipulated JIMBO price; shift/conversion logic lacked slippage protection.",
"O063":"DEX spot price used for BLP valuation; flash-loaned wstETH swaps inflated collateral.",
"O064":"Read-only reentrancy in CurveLPOracleV2 manipulated LP price during pool callback.",
"O065":"Flash loan moved prices across connected pools; captured temporary imbalance.",
"O066":"Two LP tokens sharing CMLT-LP name mapped to wrong pools; price differential exploited.",
"O067":"1% burn on transfer + skim() created pool imbalance arbitraged for 176 ETH.",
"O068":"Flash-loan price inflation + repeated buy/sell at manipulated prices exploited economic model.",
"O069":"Donation inflated calcTokenPrice (total_holdings/token_supply), boosted UZD 3.5× before withdrawal.",
"O070":"Low-liquidity cSwap prices for stOSMO/LUNA/WMATIC manipulated → borrowed CMST.",
"O071":"ERC4626 linear-pool token rate manipulated to drain boosted pool liquidity.",
"O072":"DODO X flash loan pumped EAC on PancakeSwap, then sold inflated position.",
"O073":"22M USDT swapped through pair to inflate token price, then drained protocol.",
"O074":"Pool balance manipulation across AMM drained ~$175K.",
"O075":"Slippage calculations across liquidity pools manipulated with flash loans, drained ~$2.2M.",
"O076":"Attacker burned tokens to shrink total supply, inflating price, then sold.",
"O077":"Flash-loaned BUSD→WBNB manipulation of pool price extracted ~$165K.",
"O078":"Binance Oracle fed snBNB at $77B → thin-liquidity buys + unintended liquidations.",
"O079":"Pyth price staleness + Osmosis fee market allowed profitable stale-price trades.",
"O080":"Deposit thresholds too wide (−50%/+100%); flash-loan price swings drained vaults (~$4.5M).",
"O081":"11M CFX flash loan bought 24.6M PPI, inflating price used as collateral to borrow CFX.",
"O082":"Borrowing enabled early; 1 WETH flash loan deposited to manipulate oracle, overborrowed 457 ETH.",
"O083":"Missing Chainlink fallback in proactive MM; 7.7M WOO flash loan crashed price for ~$8.75M.",
"O084":"Inflated token price to exploit invitation-reward mechanism (~391 WBNB).",
"O085":"Repeated collateral entries inflated perceived collateral value; borrowed 322K STX.",
"O086":"Flash loan manipulated Z123 trading pair price for ~$136K extraction.",
"O087":"Transfer logic called sync before processing incoming tokens; flash loan manipulated reserves.",
"O088":"Reserve balance calculation flaw manipulated STM pools (~$105K).",
"O089":"$3.8B flash loans corrupted 5 of 11 USDe price sources via Curve pools; ~$20M drained.",
"O090":"Second exploit reused stolen sUSDe collateral because market wasn't frozen / permissions not revoked.",
"O091":"Private key compromise → oracle contract ownership transferred, price feeds manipulated.",
"O092":"swapBurn mechanism + flash loans manipulated UPS price and drained PancakeSwap pair.",
"O093":"Price feed stale for 570 days (MPH at ~9.4e14) → excessive borrows.",
"O094":"Repeated add/remove liquidity earned rewards at inflated CUT price; ~$1.4M drained.",
"O095":"Auto-burn on pair transfers changed reserves, letting attacker swap FireTokens for overpriced ETH.",
"O096":"PAXG/USDC oracle SCALE_FACTOR off by 10^12 → $350 deposit withdrew ~$250K.",
"O097":"Balance checks disabled after callback allowed arbitrary swaps / NAS price manipulation.",
"O098":"Oracle misconfiguration while adding solvBTC let attacker borrow with minimal collateral.",
"O099":"Granted spot-price reliance enabled manipulation and >$450K extraction.",
"O100":"Manipulable price dependency / oracle allowed value extraction (~$447K).",
"O101":"1.4M BOO flash loan collapsed SpookySwap; oracle valued BOO at $1.37T → massive loans.",
"O102":"Pool reserve / price function manipulation drained 84.7 ETH.",
"O103":"Flash-loan oracle manipulation; public technical details limited (~$2M).",
"O104":"Burn-to-dead + sync on transfers manipulated PancakeSwap reserves.",
"O105":"Oracle manipulation drained S Market and Stablecoin Market (~$700K).",
"O106":"ETH/USD oracle lacked freshness and rate limits; opened low, closed high (~$7.5M).",
"O107":"cNuma collateral valuation lacked spot-manipulation protection; flash-minted nuBTC distorted prices.",
"O108":"Spot-price oracle manipulation inflated staking reward calculations.",
"O109":"Manipulated RateX PT token pricing enabled undercollateralized loans (~$5.8M).",
"O110":"Decimal precision mismatch in tETH oracle triggered wrongful liquidations (~918 ETH).",
"O111":"Donation to deprecated fsGLP/dGLP vault inflated GLP rate used as collateral.",
"O112":"Stale but valid Chainlink report allowed 100× long open/close same tx (~$291K).",
"O113":"Attacker-supplied path + fake token transferFrom bypassed price check.",
"O114":"WETH/aspLONGsUSDe price misconfigured in user-created pod → ~$207K.",
"O115":"Worthless-token deposits + self-trading inflated internal AMM value (no external oracle).",
"O116":"Single Uniswap pair spot price flash-manipulated; transaction limits bypassed, $1.9M drained.",
"O117":"update_v2 lacked assertion/access control → attacker set arbitrary pair prices.",
"O118":"Chainlink wrstETH mispriced at ~$5.8M; flash-loan borrows against false collateral.",
"O119":"Uniswap spot manipulation forced vault swapToWETH to buy at inflated price.",
"O120":"Glide LP price oracle manipulated on Elastos; drained ELA/USDC.",
"O121":"Permissionless oracle update + synchronous Curve spot + pre-approved Weiroll paths; $4.2M.",
"O122":"cbETH oracle missing exchange-rate multiply ($1.12 vs ~$2,200) → abnormal liquidations/borrows.",
"O123":"Predictable BTC/MUSD oracle update timing exploited via systematic trading (~$401K).",
"O124":"Thin USTRY market pumped $1.06→$106.74; lacked liquidity checks/anomaly detection ($10.97M).",
"O125":"BTC/USD feed used for USDC (~10^12× discrepancy) → borrowed 187 ETH for 8 USDC.",
"O126":"CAPO snapshot wstETH 1.1939 vs 1.228 → liquidated 34 healthy E-Mode positions (~$862K).",
"O127":"Live Pancake V3 spot in withdrawal logic, no TWAP; $5M drained.",
"O128":"Thin TUR-NOBEL pool spot inflated reward calculations via referral account (~$133K).",
"O129":"Bought nearly all LML, burned tokens, manipulated TWAP, claimed inflated staking rewards.",
"O130":"Same-tx flash dump of CES into Algebra pool depressed spot, inflating staking redemption payouts.",
"O131":"Immutable oracle priced wstUSR at 1.133 vs market 0.12 + missing share-mint accounting.",
"O132":"Flash-loan one-sided liquidity skewed vAMM ratio, oversized PnL without manipulation guard.",
"O133":"Attacker deployed fake tokens + 8 Ref pools; oracle accepted attacker-created pool prices.",
"O134":"Misconfigured oracle price validation let DEX pair manipulation inflate collateral.",
"O135":"Incorrect oracle price data exploited to extract value (~$32.85K).",
"O136":"UniV4 ETH/PERP pool manipulated; leveraged longs opened then reversed; MAX_LIQS_PER_BLOCK left bad debt.",
"O137":"Pancake live spot used to value USD rewards; recycled flash capital via helper accounts drained rewards.",
"O138":"Suspected price/liquidity manipulation on Arbitrum (~$153K; mechanism partly unconfirmed).",
"O139":"Uniswap V2 spot pump made staking record $2.5M principal for 713 EFI, repeated 100×.",
"O140":"Suspected oracle/liquidity manipulation drained AROS/USDT PancakeSwap pair (~$295K).",
"O141":"Burn/sync helpers repeatedly skewed Pancake reserves; arbitraged USDT out (~$50K).",
"O142":"Flash-loan price manipulation inflated referral rewards redeemed at inflated rate.",
"O143":"wGOOGLx exchange rate / missing oracle fallback inflated xStock collateral ~7,700%.",
"O144":"250 SAUCE (~$5) collateral; fabricated Supra price inflated 12 orders → borrowed 6.63M USDC + WHBAR.",
"O145":"Oracle price feed manipulation affected perp vault deposit/withdraw logic (~$1.34M).",
"O146":"Spotter accepted fake low BTCB price; no drawdown limits/floors triggered healthy vault liquidations.",
"O147":"Stale SOLID feed fell back to ~par 0.999 vs 22.2 SUPRA → minted unbacked CASH.",
"O148":"Donate-and-sync inflated Pancake LPD/USDC price, raising interest owed paid by burning LP.",
"O149":"Suspected liquidity-pool manipulation (~$907K); reproduction uses Moolah/Venus flash loans.",
"O150":"Unknown root cause involving M-EVIL_ORACLE token; mechanism undisclosed ($3.6K).",
"O151":"FOX spot snapshot read before same-tx pool move; bond minted at stale pre-swap price.",
"O152":"Vault valued V3 position via slot0 during mint/burn, no TWAP; 2.94 WETH profit.",
"O153":"Illiquid MAMO spot inflated; borrowed cbBTC/ETH/USDC/wstETH (~$8.7M).",
"O154":"Replaced Switchboard guardian keys (all 14), set arbitrary IOTA price; minted VUSD + liquidated.",
"O155":"Compromised Switchboard oracle data on Sui bypassed cross-check safeguards.",
"O156":"Default PriceFeed valued HUG ~10M× high; re-enabled instant collateral path let attacker borrow.",
"O157":"Uniswap V3 slot0 manipulated; hypervisor currentTick()/getTotalAmounts() mispriced shares.",
"O158":"getMarketUnitPrice from same-block order fills self-traded on both sides to inflate collateral.",
"O159":"V3 slot0 sole BTX price; flash dump manipulated LP mint contributions, drained BTX.",
"O160":"Strategy NAV = Convex-staked Curve LP balanceOf × spot virtual price; donation/stake inflated share price.",
"O161":"Illiquid NSTR spot reached Pragma oracle (2 sources), inflated collateral → borrowed $3.5M.",
"O162":"Hyperliquid order-book BBO midpoint without TWAP/deviation settled leveraged PnL; $1.28M.",
"O163":"Off-chain pricing module supplied wrong prices → mispriced ETH puts paid >$1M.",
"O164":"Deposits/withdrawals injected artificial price observations into CL pool oracle; LP losses.",
"O165":"Live vs stored hyloSOL exchange-rate discrepancy (~13%) exploited across 11 flash-loan rounds.",
"O166":"Proxy traded from pool reserves with no reference price; flash loan skewed YYDS/USDT.",
}


def main():
    cases = json.load(open(os.path.join(ROOT, "data/oracle_cases.json")))
    ids = [c["id"] for c in cases]
    assert len(cases) == 166 and len(set(ids)) == 166, "expected 166 unique cases"
    missing = [i for i in ids if i not in PRIMARY or i not in NOTE]
    assert not missing, f"missing pattern/note for {missing}"

    for c in cases:
        c["pattern"] = PRIMARY[c["id"]]
        c["also"] = TAGS.get(c["id"], [])
        c["mechanism"] = NOTE[c["id"]]
        c["flash_loan"] = flash_loan_evidence(c)
    json.dump(cases, open(os.path.join(ROOT, "data/oracle_cases_tagged.json"), "w"), indent=2)

    counts = {}
    for c in cases:
        for p in [c["pattern"]] + c["also"]:
            counts[p] = counts.get(p, 0) + 1
    n_explicit = sum(1 for c in cases if c["flash_loan"] == "explicit")
    n_poc_ev = sum(1 for c in cases if c["flash_loan"] == "poc_evidence")
    n_unconf = sum(1 for c in cases if c["flash_loan"] == "unconfirmed")
    n_flash = n_explicit + n_poc_ev

    def fl_label(c):
        return "desc" if c["flash_loan"] == "explicit" else (
            "PoC" if c["flash_loan"] == "poc_evidence" else "—")

    def case_row(c, with_chain=False):
        loss = f"${c['amount_usd']:,}" if c.get("amount_usd") else "—"
        mech = c["mechanism"].replace("|", "/")
        poc = f"[PoC](../{c['poc_local']})" if c.get("poc_local") else "—"
        if with_chain:
            return (f"| {c['id']} | {c['date']} | {c['name']} | {','.join(c['chain'])} | "
                    f"{loss} | {c['pattern']} | {mech} | {poc} |")
        return (f"| {c['id']} | {c['date']} | {c['name']} | {c['pattern']} | "
                f"{mech} | {poc} |")

    # ---------------------------------------------------------------- cases/index.md
    head = [
        "# Oracle Manipulation Case Library\n",
        "All **166** DeFiLlama 'Oracle Manipulation' incidents (O001–O166), each with a",
        "one-line mechanism note and curated pattern tags. Pattern cards (blind package)",
        "live in [`../../blind/patterns/`](../../blind/patterns/README.md); machine-readable data (including the",
        "original DeFiLlama description) is in [`../data/oracle_cases_tagged.json`](../data/oracle_cases_tagged.json).",
        "PoC links point to verified DeFiHackLabs reproductions copied into",
        "[`../benchmark/dfhl_pocs/`](../benchmark/dfhl_pocs/).\n",
        f"**Flash-loan evidence:** **{n_flash} of 166** cases have direct evidence of flash-loan/",
        f"flash-swap execution — **{n_explicit}** explicit in the DeFiLlama description and",
        f"**{n_poc_ev}** additional cases whose PoC code uses a flash loan/flash swap. The other",
        f"**{n_unconf}** are not confirmed either way. Full list:",
        "[`flash-loan-cases.md`](flash-loan-cases.md). `FL` below = `desc` / `PoC`.\n",
        "## Pattern frequency (primary tag)\n",
        "| Pattern | Name | Primary cases | Share | Card |",
        "|---|---|---:|---:|---|",
    ]
    for p in sorted(PATTERNS):
        n = sum(1 for c in cases if c["pattern"] == p)
        name, fn = PATTERNS[p]
        head.append(f"| {p} | {name} | {n} | {n/len(cases)*100:.0f}% | [{p}](../../blind/patterns/{fn}) |")
    head.append(
        "\n> **67% of primary cases are P01/P04/P07/P10** (111 of 166): live spot prices,\n"
        "> manipulable LP/vault valuation, misconfigured feeds, and thin-liquidity sources.\n"
        "> P01 alone is 43% (71 cases). Do not spend all your time on exotic oracle designs.\n"
    )
    head.append("## All cases by primary pattern\n")

    sections = [ "\n".join(head) ]
    for p in sorted(PATTERNS):
        name, fn = PATTERNS[p]
        cs = [c for c in cases if c["pattern"] == p]
        lines = [
            f"\n## {p} — {name}\n",
            f"Pattern card: [`blind/patterns/{fn}`](../../blind/patterns/{fn}) · "
            f"primary cases: **{len(cs)}** · total mentions incl. cross-tags: **{counts.get(p,0)}**\n",
            "| ID | Date | Protocol | Chain | Loss | FL | Also | Mechanism | PoC |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for c in cs:
            loss = f"${c['amount_usd']:,}" if c.get("amount_usd") else "—"
            also = ", ".join(c["also"]) if c["also"] else "—"
            mech = c["mechanism"].replace("|", "/")
            if c.get("poc_local"):
                poc = f"[PoC](../{c['poc_local']})"
            else:
                poc = "—"
            lines.append(f"| {c['id']} | {c['date']} | {c['name']} | {','.join(c['chain'])} "
                         f"| {loss} | {fl_label(c)} | {also} | {mech} | {poc} |")
        sections.append("\n".join(lines))
    os.makedirs(os.path.join(ROOT, "cases"), exist_ok=True)
    open(os.path.join(ROOT, "cases/index.md"), "w").write("\n".join(sections) + "\n")

    # ---------------------------------------------------------------- cases/case-notes.md
    notes = [
        "# All 166 Cases — One-Line Mechanism Notes\n",
        "Compact lookup: case ID → primary/cross patterns → mechanism → original DeFiLlama",
        "description file. `FL` = flash-loan evidence (`desc` / `PoC` / `—` unconfirmed).\n",
        "| ID | Date | Protocol | Primary | FL | Also | Mechanism |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in sorted(cases, key=lambda x: x["id"]):
        notes.append(f"| {c['id']} | {c['date']} | {c['name']} | {c['pattern']} | "
                     f"{fl_label(c)} | {','.join(c['also']) or '—'} | "
                     f"{c['mechanism'].replace('|','/')} |")
    open(os.path.join(ROOT, "cases/case-notes.md"), "w").write("\n".join(notes) + "\n")

    # ---------------------------------------------------------------- cases/flash-loan-cases.md
    fl = [
        "# Flash-Loan Oracle Manipulation Cases\n",
        "Evidence-based subset of the 166 cases, for prioritizing **flash-loan-funded** oracle",
        "manipulation. A flash loan is the execution mechanism, not a separate attack pattern:",
        "see [`../../blind/patterns/flash-loan-execution.md`](../../blind/patterns/flash-loan-execution.md) and",
        "[`../../blind/AGENTS.md`](../../blind/AGENTS.md).\n",
        "| Evidence level | Meaning | Cases |",
        "|---|---|---:|",
        f"| `explicit` | DeFiLlama description explicitly names a flash loan / flash swap / flash mint / flash liquidity | {n_explicit} |",
        f"| `poc_evidence` | Curated DeFiHackLabs PoC uses a flash loan/flash swap callback or documents one in comments (description does not say so) | {n_poc_ev} |",
        f"| **Total direct evidence** | `FL` column = `desc` or `PoC` | **{n_flash}** |",
        f"| `unconfirmed` | No direct evidence in description or available PoC — not proof a flash loan was absent | {n_unconf} |",
        "\n> PoC evidence means the reproduction uses a flash loan/flash swap; a real incident may",
        "> have used one even when the description and PoC do not mention it. For the strict",
        "> flash-loan-only subset, start with the `explicit` table and verify the attack is atomic",
        "> and profitable after the loan premium (see the execution lens).\n",
        f"## Direct flash-loan evidence by primary pattern ({n_flash} cases)\n",
        "Patterns with no directly evidenced primary case are omitted. Thin-liquidity spot",
        "moves are usually primary P01, so a thin pool can still be flash-loan vulnerable",
        "even when P10 itself has no directly evidenced primary cases.\n",
        "| Pattern | Name | Total | explicit | poc_evidence |",
        "|---|---|---:|---:|---:|",
    ]
    for p in sorted(PATTERNS):
        cs = [c for c in cases if c["pattern"] == p and c["flash_loan"] != "unconfirmed"]
        if not cs:
            continue
        ex = sum(1 for c in cs if c["flash_loan"] == "explicit")
        pe = sum(1 for c in cs if c["flash_loan"] == "poc_evidence")
        fl.append(f"| {p} | {PATTERNS[p][0]} | {len(cs)} | {ex} | {pe} |")
    fl += [
        f"\n## Explicit in description ({n_explicit})\n",
        "| ID | Date | Protocol | Chain | Pattern | Loss | Mechanism | PoC |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for c in sorted(cases, key=lambda x: x["id"]):
        if c["flash_loan"] == "explicit":
            fl.append(case_row(c, with_chain=True))
    fl += [
        f"\n## Additional flash-loan evidence in PoC code ({n_poc_ev})\n",
        "| ID | Date | Protocol | Primary | Mechanism | PoC |",
        "|---|---|---|---|---|---|",
    ]
    for c in sorted(cases, key=lambda x: x["id"]):
        if c["flash_loan"] == "poc_evidence":
            fl.append(case_row(c, with_chain=False))
    fl += [
        f"\n## Unconfirmed — no direct flash-loan evidence ({n_unconf})\n",
        "Not ruled out; these cases may still be atomic flash-loan attacks in reality. Check",
        "manually before excluding them.\n",
        "| ID | Date | Protocol | Primary | Mechanism | PoC |",
        "|---|---|---|---|---|---|",
    ]
    for c in sorted(cases, key=lambda x: x["id"]):
        if c["flash_loan"] == "unconfirmed":
            fl.append(case_row(c, with_chain=False))
    open(os.path.join(ROOT, "cases/flash-loan-cases.md"), "w").write("\n".join(fl) + "\n")

    print("tagged", len(cases), "cases; wrote cases/index.md, cases/case-notes.md, "
          "cases/flash-loan-cases.md")
    print(f"flash-loan evidence: explicit={n_explicit} poc_evidence={n_poc_ev} "
          f"total={n_flash} unconfirmed={n_unconf}")
    for p in sorted(PATTERNS):
        n = sum(1 for c in cases if c["pattern"] == p)
        print(f"  {p} {n:3d}  {PATTERNS[p][0]}")

if __name__ == "__main__":
    main()
