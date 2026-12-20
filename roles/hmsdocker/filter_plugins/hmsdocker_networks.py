"""Filters for lists of IP addresses and subnets (standard library only, no netaddr)."""

import ipaddress


def _network(entry):
    """The entry as a network (a bare address is a /32 or /128), or None when it is not one"""
    try:
        return ipaddress.ip_network(str(entry).strip(), strict=False)
    except ValueError:
        return None


def _covered(network, networks):
    return any(network.version == other.version and network.subnet_of(other) for other in networks)


def hmsdocker_missing_entries(wanted, existing=()):
    """The entries of `wanted` that `existing` and the rest of `wanted` do not already cover, in order.

    An IP address or subnet is covered by an equal or larger subnet: with 172.27.0.0/16 in either
    list, 172.27.1.0/24 is left out. Other entries, such as hostnames, are covered only by the same
    text. Entries are returned as given; compare lowercased lists, as IPv6 can be written in either case.
    """
    existing = [str(entry).strip() for entry in existing]
    covering = [network for network in map(_network, existing) if network is not None]
    wanted = [str(entry).strip() for entry in wanted]
    wanted_networks = [_network(entry) for entry in wanted]

    missing = []
    for entry, network in zip(wanted, wanted_networks):
        if network is None:
            if entry and entry not in existing and entry not in missing:
                missing.append(entry)
            continue
        if _covered(network, covering):
            continue
        # A larger subnet elsewhere in the list covers it (an equal one only when it came first)
        if any(
            other is not None
            and other.version == network.version
            and other != network
            and network.subnet_of(other)
            for other in wanted_networks
        ):
            continue
        missing.append(entry)
        covering.append(network)
    return missing


class FilterModule:
    def filters(self):
        return {"hmsdocker_missing_entries": hmsdocker_missing_entries}
