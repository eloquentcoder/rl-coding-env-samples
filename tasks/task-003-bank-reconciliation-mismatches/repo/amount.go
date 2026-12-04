package recon

import (
	"fmt"
	"strconv"
	"strings"
)

// ParseAmount converts a statement amount such as "1,234.50" to kobo.
func ParseAmount(s string) (int64, error) {
	clean := strings.ReplaceAll(strings.TrimSpace(s), ",", "")
	if clean == "" {
		return 0, fmt.Errorf("empty amount")
	}
	naira, err := strconv.ParseFloat(clean, 64)
	if err != nil || naira < 0 {
		return 0, fmt.Errorf("invalid amount %q", s)
	}
	return int64(naira * 100), nil
}
