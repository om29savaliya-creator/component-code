# =============================================================================
# breadboard.py  —  Layer 1: Connectivity Model
# =============================================================================
# Defines the physical structure and node connectivity of the breadboard.
# This layer answers ONE question only:
#   "Which physical pins are electrically connected to which node?"
#
# NO voltage, NO current, NO component logic lives here.
# Voltage is computed by the Circuit Solver (solver.py — Layer 3).
# =============================================================================


class Node:
    """
    Represents a single electrical node on the breadboard.
    A node is any group of points directly connected together (zero resistance).
    Tracks which physical holes are occupied (have a wire/leg plugged in).
    """

    def __init__(self, node_id):
        self.node_id = node_id
        self.occupied_pins = set()      # physical holes currently in use

    def occupy(self, pin_label):
        """Mark a hole as physically occupied (wire or component leg plugged in)."""
        if pin_label in self.occupied_pins:
            print(f"Error: Pin '{pin_label}' on node '{self.node_id}' is already occupied.")
            return False
        self.occupied_pins.add(pin_label)
        return True

    def free(self, pin_label):
        """Free a hole (wire or component leg removed)."""
        self.occupied_pins.discard(pin_label)

    def is_occupied(self, pin_label):
        """Check if a specific hole is currently occupied."""
        return pin_label in self.occupied_pins

    def __repr__(self):
        return f"Node(id='{self.node_id}', occupied={self.occupied_pins})"


# =============================================================================

class ConnectionZone:
    """
    Base class for any connectable area (Breadboard, PowerRail, etc.).
    Centralizes common plug, unplug, query, and lookup operations.
    Subclasses only need to implement `_resolve(target)` to map an input
    address (such as '3C' or port 0) to a (Node, pin_label) pair.
    """

    def _resolve(self, target):
        """
        Translates a physical address into (Node, pin_label).
        Must be implemented by subclasses. Returns (None, None) on validation failure.
        """
        raise NotImplementedError("Subclasses must implement _resolve()")

    def plug_in(self, target):
        """
        Physically occupy a pin hole or port.
        Returns the Node this connection belongs to, or None on failure.
        """
        node, label = self._resolve(target)
        if node is None:
            return None
        return node if node.occupy(label) else None

    def unplug(self, target):
        """Free a pin hole or port."""
        node, label = self._resolve(target)
        if node is not None:
            node.free(label)

    def is_occupied(self, target):
        """Check whether a specific hole or port is occupied."""
        node, label = self._resolve(target)
        if node is None:
            return False
        return node.is_occupied(label)

    def get_node(self, target):
        """Return the electrical Node that this target address connects to."""
        node, _ = self._resolve(target)
        return node


# =============================================================================

class PowerRail(ConnectionZone):
    """
    Represents a power rail — the long +/- strips on the sides of the breadboard.
    The entire rail is ONE electrical node (all ports are shorted together).
    Stores NO voltage — voltage is assigned externally by the Circuit Solver.
    """

    DEFAULT_TOTAL_PORTS = 50

    def __init__(self, rail_id, total_ports=DEFAULT_TOTAL_PORTS):
        self.rail_id = rail_id
        self.total_ports = total_ports
        self.node = Node(node_id=f"rail_{rail_id}")

    def _resolve(self, port_no):
        """Maps a port number (0 to total_ports - 1) to the rail's single Node."""
        if not isinstance(port_no, int) or not (0 <= port_no < self.total_ports):
            print(f"Error: Rail '{self.rail_id}' - Port {port_no} invalid. Valid: 0 to {self.total_ports - 1}.")
            return None, None
        return self.node, port_no

    def __repr__(self):
        return f"PowerRail(id='{self.rail_id}', ports={self.total_ports}, node={self.node})"


# =============================================================================

class Breadboard(ConnectionZone):
    """
    Represents the main working area of the breadboard.
    Maps pin IDs like '3C' or '55H' to their electrical nodes.

    Physical rule:
        There are 10 pins per row: A, B, C, D, E (Left) and F, G, H, I, J (Right).
        - Left bank pins (A, B, C, D, E) share one electrical node: row_{r}_L
        - Right bank pins (F, G, H, I, J) share a separate electrical node: row_{r}_R
        - The center divider/trough electrically isolates the left from the right bank.

    This class stores NO voltage — it is a pure connectivity model.
    """

    LEFT_PINS  = ['A', 'B', 'C', 'D', 'E']
    RIGHT_PINS = ['F', 'G', 'H', 'I', 'J']
    VALID_PINS = LEFT_PINS + RIGHT_PINS
    DEFAULT_TOTAL_ROWS = 60

    def __init__(self, total_rows=DEFAULT_TOTAL_ROWS):
        self.total_rows = total_rows
        # Each row has two electrically separate nodes (left and right of the center groove)
        self.nodes = {}
        for r in range(1, self.total_rows + 1):
            self.nodes[(r, 'L')] = Node(node_id=f"row_{r}_L")
            self.nodes[(r, 'R')] = Node(node_id=f"row_{r}_R")

    def _resolve(self, pin_id):
        """
        Parses and validates a pin ID string like '4C' or '58H' into (Node, pin_letter).
        Returns (None, None) if the address is invalid.
        """
        pin_id = str(pin_id).strip().upper()
        if len(pin_id) < 2:
            print(f"Error: '{pin_id}' is too short to be a valid pin ID.")
            return None, None

        letter = pin_id[-1]         # last character  → pin letter
        row_part = pin_id[:-1]      # everything else → row number

        if not row_part.isdigit():
            print(f"Error: '{pin_id}' — '{row_part}' is not a valid row number.")
            return None, None

        row = int(row_part)
        if not (1 <= row <= self.total_rows):
            print(f"Error: Row {row} does not exist. Valid rows: 1 to {self.total_rows}.")
            return None, None

        # Route to left or right node depending on the column letter
        if letter in self.LEFT_PINS:
            return self.nodes[(row, 'L')], letter
        elif letter in self.RIGHT_PINS:
            return self.nodes[(row, 'R')], letter
        else:
            print(f"Error: '{pin_id}' — '{letter}' is not a valid pin. Valid pins: {', '.join(self.VALID_PINS)}.")
            return None, None

    def __repr__(self):
        return f"Breadboard(rows={self.total_rows}, valid_pins={self.VALID_PINS})"