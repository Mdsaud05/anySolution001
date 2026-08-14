import math

class CurrencyHelper:
    @staticmethod
    def format_inr(amount, with_symbol: bool = True) -> str:
        """Format an amount in standard Indian Currency Format: ₹1,25,000.50"""
        if amount is None:
            return "₹0.00" if with_symbol else "0.00"
        try:
            amt = float(amount)
        except (ValueError, TypeError):
            return "₹0.00" if with_symbol else "0.00"

        is_negative = amt < 0
        amt = abs(amt)

        # Split whole and decimal parts
        formatted_dec = f"{amt:.2f}"
        parts = formatted_dec.split(".")
        whole = parts[0]
        fraction = parts[1]

        if len(whole) <= 3:
            result = whole
        else:
            last_three = whole[-3:]
            other = whole[:-3]
            # Group in 2s
            groups = []
            while other:
                groups.insert(0, other[-2:])
                other = other[:-2]
            result = ",".join(groups) + "," + last_three

        res = f"{result}.{fraction}"
        if is_negative:
            res = f"-{res}"
        return f"₹{res}" if with_symbol else res

    @staticmethod
    def format_inr_short(amount) -> str:
        """Short Indian currency format: ₹1.25 L, ₹5.4 K, ₹2.5 Cr"""
        if amount is None:
            return "₹0"
        try:
            amt = float(amount)
        except (ValueError, TypeError):
            return "₹0"

        symbol = "₹"
        if amt >= 10_000_000:  # 1 Crore
            return f"{symbol}{amt / 10_000_000:.2f} Cr"
        if amt >= 100_000:  # 1 Lakh
            return f"{symbol}{amt / 100_000:.2f} L"
        if amt >= 1_000:
            return f"{symbol}{amt / 1_000:.1f} K"
        return f"{symbol}{amt:.2f}"

    @staticmethod
    def to_inr(amount, from_currency: str = "USD") -> float:
        if from_currency.upper() == "INR":
            return float(amount)
        rate = 83.00
        return float(amount) * rate

# Export convenience functions
format_inr = CurrencyHelper.format_inr
format_inr_short = CurrencyHelper.format_inr_short
to_inr = CurrencyHelper.to_inr
