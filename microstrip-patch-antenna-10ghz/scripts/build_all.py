"""Regenerate everything under data/ and figures/, then print the design table."""

import design_equations
import export_data
import plot_results

if __name__ == "__main__":
    export_data.main()
    plot_results.main()
    design_equations.main()
