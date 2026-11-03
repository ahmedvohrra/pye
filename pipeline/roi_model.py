"""Kiosk-versus-labour ROI, built only on numbers a prospect can check.

Why it is built this way. Every "kiosks cut labour by 30%" figure on the open
web comes from a kiosk vendor's own marketing. None of it is independent, and a
prospect who checks will find that out. So this model never claims a saving.

It inverts the question instead: given what Pye costs, how little counter time
does the kiosk have to remove before it pays for itself? That needs no vendor
claim at all, only a wage and a price. The answer comes out in minutes per day,
which is the form an operator can judge instantly.

Sources, all citable:
  Chicago minimum wage    $17.05/hr from 2026-07-01, employers with 4+ staff
                          chicago.gov, Business Affairs and Consumer Protection
  New York City minimum   $17.00/hr, 2026
  US mean, fast food and counter workers (SOC 35-3023)
                          $15.46/hr mean, $15.00 median, BLS OEWS May 2025

The loaded multiplier covers employer payroll tax (FICA 7.65%), unemployment
insurance and workers comp. 1.20 is deliberately conservative for QSR; real
fully-loaded cost is often higher once benefits and turnover are counted.

  python roi_model.py --price 299
  python roi_model.py --price 299 --market chicago --hours-open 14
"""
import argparse

WAGES = {
    'chicago': ('Chicago minimum wage, 4+ employees, from 1 Jul 2026', 17.05),
    'nyc': ('New York City minimum wage, 2026', 17.00),
    'us': ('US mean, fast food and counter workers, BLS OEWS May 2025', 15.46),
    'la': ('Los Angeles city minimum wage', 17.24),
    'sf': ('San Francisco minimum wage', 18.67),
    'sandiego': ('San Diego minimum wage', 16.85),
    'ca': ('California state minimum wage, from 1 Jan 2026', 16.90),
    'ca_fastfood': ('California fast food minimum, chains with 60+ US locations, AB 1228', 20.00),
    # Alabama has no state minimum, so the federal $7.25 floor applies on paper.
    # Nobody actually staffs a counter at that rate, so the BLS state mean is the
    # honest input. Using $7.25 would understate the saving and read as a trick.
    'birmingham': ('Alabama mean, fast food and counter workers, BLS OEWS May 2025', 12.31),
}
LOADED = 1.20
DAYS_PER_MONTH = 30


def model(price, wage, hours_open, days=DAYS_PER_MONTH):
    loaded = wage * LOADED
    # hours the kiosk must remove per month to cover its own cost
    hours_needed = price / loaded
    minutes_per_day = hours_needed / days * 60
    # what one full counter shift costs, for scale
    shift_month = loaded * hours_open * days
    return {
        'loaded_hourly': loaded,
        'hours_needed_month': hours_needed,
        'minutes_per_day': minutes_per_day,
        'pct_of_one_shift': hours_needed / (hours_open * days) * 100,
        'one_position_month': shift_month,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--price', type=float, required=True,
                    help='what the restaurant pays Pye per month, all in')
    ap.add_argument('--market', default='chicago', choices=list(WAGES))
    ap.add_argument('--hours-open', type=float, default=12.0,
                    help='hours a day the counter is staffed')
    a = ap.parse_args()

    label, wage = WAGES[a.market]
    r = model(a.price, wage, a.hours_open)

    print(f'\nMarket   : {label}')
    print(f'Wage     : ${wage:.2f}/hr, ${r["loaded_hourly"]:.2f}/hr fully loaded (x{LOADED})')
    print(f'Pye cost : ${a.price:.0f}/month per location\n')
    print(f'One staffed counter position, {a.hours_open:.0f}h/day, costs '
          f'${r["one_position_month"]:,.0f}/month.\n')
    print('To pay for itself the kiosk has to remove:')
    print(f'   {r["hours_needed_month"]:.1f} counter hours a month')
    print(f'   {r["minutes_per_day"]:.0f} minutes a day')
    print(f'   {r["pct_of_one_shift"]:.1f}% of one position\n')
    print('Everything past that is margin. No vendor statistic is used or needed.')


if __name__ == '__main__':
    main()
