from decimal import Decimal

from django.conf import settings
from django.utils.safestring import mark_safe


def format(number, decimal_sep, decimal_pos=None, grouping=0, thousand_sep='',
           force_grouping=False, use_l10n=None):
    """
    Get a number (as a number or string), and return it as a string,
    using formats defined as arguments:

    * decimal_sep: Decimal separator symbol (for example ".")
    * decimal_pos: Number of decimal positions
    * grouping: Number of digits in every group limited by thousand separator.
        For non-uniform digit grouping, it can be a sequence with the number
        of digit group sizes following the format used by the Python locale
        module in locale.localeconv() LC_NUMERIC grouping (e.g. (3, 2, 0)).
    * thousand_sep: Thousand separator symbol (for example ",")
    """
    use_grouping = (use_l10n or (use_l10n is None and settings.USE_L10N)) and settings.USE_THOUSAND_SEPARATOR
    use_grouping = use_grouping or force_grouping
    use_grouping = use_grouping and grouping != 0
    # Make the common case fast
    if isinstance(number, int) and not use_grouping and not decimal_pos:
        return mark_safe(number)
    # sign
    sign = ''
    if isinstance(number, Decimal):
        # Format values with more than 200 digits (an arbitrary cutoff) using
        # scientific notation to avoid high memory usage in {:f}'.format().
        _, digits, exponent = number.as_tuple()
        if abs(exponent) + len(digits) > 200:
            # If decimal_pos is specified, check if the number would round to zero.
            # If so, format it as zero instead of using scientific notation.
            if decimal_pos is not None:
                # Check if abs(number) < 0.5 * 10^(-decimal_pos), which would round to zero.
                # For very small numbers, comparing exponents is more efficient than quantize().
                if exponent < 0:  # number is less than 1
                    # For a number to round to zero with decimal_pos precision,
                    # it must be smaller than 5 * 10^(-(decimal_pos+1))
                    # This means the most significant digit must be at position -(decimal_pos+1) or smaller,
                    # and if at exactly -(decimal_pos+1), the digit must be < 5
                    num_digits = len(digits)
                    # Position of the most significant digit (1-indexed from decimal point)
                    most_sig_digit_pos = -exponent - num_digits + 1
                    # If the most significant digit is beyond decimal_pos, it rounds to zero
                    if most_sig_digit_pos > decimal_pos:
                        str_number = '{:f}'.format(Decimal(0))
                    elif most_sig_digit_pos == decimal_pos + 1 and digits[0] < 5:
                        # Right at the rounding boundary, check if first digit is less than 5
                        str_number = '{:f}'.format(Decimal(0))
                    else:
                        # The number doesn't round to zero, use scientific notation.
                        number = '{:e}'.format(number)
                        coefficient, exponent = number.split('e')
                        # Format the coefficient.
                        coefficient = format(
                            coefficient, decimal_sep, decimal_pos, grouping,
                            thousand_sep, force_grouping, use_l10n,
                        )
                        return '{}e{}'.format(coefficient, exponent)
                else:
                    # Positive exponent means the number is >= 1, can't round to zero
                    number = '{:e}'.format(number)
                    coefficient, exponent = number.split('e')
                    # Format the coefficient.
                    coefficient = format(
                        coefficient, decimal_sep, decimal_pos, grouping,
                        thousand_sep, force_grouping, use_l10n,
                    )
                    return '{}e{}'.format(coefficient, exponent)
            else:
                number = '{:e}'.format(number)
                coefficient, exponent = number.split('e')
                # Format the coefficient.
                coefficient = format(
                    coefficient, decimal_sep, decimal_pos, grouping,
                    thousand_sep, force_grouping, use_l10n,
                )
                return '{}e{}'.format(coefficient, exponent)
        else:
            str_number = '{:f}'.format(number)
    else:
        str_number = str(number)
    if str_number[0] == '-':
        sign = '-'
        str_number = str_number[1:]
    # decimal part
    if '.' in str_number:
        int_part, dec_part = str_number.split('.')
        if decimal_pos is not None:
            dec_part = dec_part[:decimal_pos]
    else:
        int_part, dec_part = str_number, ''
    if decimal_pos is not None:
        dec_part = dec_part + ('0' * (decimal_pos - len(dec_part)))
    dec_part = dec_part and decimal_sep + dec_part
    # grouping
    if use_grouping:
        try:
            # if grouping is a sequence
            intervals = list(grouping)
        except TypeError:
            # grouping is a single value
            intervals = [grouping, 0]
        active_interval = intervals.pop(0)
        int_part_gd = ''
        cnt = 0
        for digit in int_part[::-1]:
            if cnt and cnt == active_interval:
                if intervals:
                    active_interval = intervals.pop(0) or active_interval
                int_part_gd += thousand_sep[::-1]
                cnt = 0
            int_part_gd += digit
            cnt += 1
        int_part = int_part_gd[::-1]
    return sign + int_part + dec_part
