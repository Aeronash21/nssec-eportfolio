# week 4 – worm propagation simulation (no real network traffic, just random numbers)
# a /20 address space (16 subnets of 256 addresses); hosts only live in a few dense subnets,
# like a real organisation, so most of the space is empty
import random

addressSpace = 4096
subnetSize = 256


def buildNetwork(hostCount=1000, vulnerableShare=0.35, usedSubnets=5, seed=0):
    rng = random.Random(seed)
    subnets = rng.sample(range(addressSpace // subnetSize), usedSubnets)
    addresses = [s * subnetSize + i for s in subnets for i in range(subnetSize)]
    hosts = rng.sample(addresses, hostCount)
    vulnerable = set(rng.sample(hosts, int(hostCount * vulnerableShare)))
    return set(hosts), vulnerable


def pickTarget(rng, source, strategy, localBias):
    if strategy == 'local subnet' and rng.random() < localBias:
        base = source - source % subnetSize  # same /24 as the infected host
        return base + rng.randrange(subnetSize)
    return rng.randrange(addressSpace)  # anywhere in the address space


def simulate(steps=60, scansPerStep=2, strategy='random', localBias=0.75, rateLimit=None,
             detectFailures=None, hostCount=1000, vulnerableShare=0.35, usedSubnets=5, seed=0):
    # returns the share of vulnerable hosts infected after each step
    hosts, vulnerable = buildNetwork(hostCount, vulnerableShare, usedSubnets, seed)
    rng = random.Random(seed + 1)
    infected = {rng.choice(sorted(vulnerable))}
    isolated = set()  # hosts cut off by scan detection
    failures = {}
    curve = [len(infected) / len(vulnerable)]
    for _ in range(steps):
        newlyInfected = set()
        for source in infected - isolated:
            attempts = scansPerStep if rateLimit is None else min(scansPerStep, rateLimit)
            for _ in range(attempts):
                target = pickTarget(rng, source, strategy, localBias)
                if target in vulnerable and target not in infected:
                    newlyInfected.add(target)
                else:
                    failures[source] = failures.get(source, 0) + 1  # empty address or patched host
            if detectFailures is not None and failures.get(source, 0) >= detectFailures:
                isolated.add(source)  # too many failed connections: quarantined
        infected |= newlyInfected
        curve.append(len(infected) / len(vulnerable))
    return curve


def averageCurve(runs=20, **kwargs):
    curves = [simulate(seed=s, **kwargs) for s in range(runs)]
    return [sum(values) / runs for values in zip(*curves)]


def stepsToReach(curve, share=0.5):
    for step, value in enumerate(curve):
        if value >= share:
            return step
    return None  # never reached
