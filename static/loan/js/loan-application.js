// Loan Application EMI Calculator
(function() {
    'use strict';
    
    // Interest rate mapping based on tenure
    // const tenureToInterest = {
    //     6: 10,
    //     12: 11,
    //     18: 12,
    //     24: 13,
    //     36: 14,
    //     48: 15,
    //     60: 16
    // };

    const tenureToInterest = 0;
    
    // EMI calculation function
    function calculateEMI(principal, rate, time, unit) {

        // console.log('time-',time)
        // console.log('unit-', unit)

        // const rate_of_interest = ((principal * rate / 100) / 3);
        // console.log('rate_of_interest-', rate_of_interest);
        // const realizable_amount = principal + (rate_of_interest * (time/30));    
        // console.log('totalRepayment-', realizable_amount);
        // const emi = realizable_amount / time;
        // console.log('emi--', emi);

        let emi = 0, totalInterest = 0, totalRepayment = 0;
        if (unit === 'weeks'){
            const interestRatePerMonth = principal * rate / 100;
            // console.log('interestRatePerMonth-', interestRatePerMonth)
            totalRepayment = principal + interestRatePerMonth;
            // console.log('totalRepayment-', totalRepayment)
            emi = totalRepayment / time;  
            // console.log('Weekly EMI:', emi.toFixed(2));   
        }else{
            const interestRatePerMonth = parseFloat(rate / 100) / 3; 
            // console.log('interestRatePerMonth-', interestRatePerMonth)
            totalInterest = parseFloat(principal * interestRatePerMonth * (time / 30));
            // console.log('Total Interest:', totalInterest.toFixed(2)); 
            totalRepayment = parseFloat(principal + totalInterest);
            // console.log('Total Repayment:', totalRepayment.toFixed(2)); 
            emi = parseFloat(totalRepayment) / time;
            // console.log('Daily EMI:', emi.toFixed(2));
        }
        return emi.toFixed(2);
        // return Math.round(emi);
    }
    
    // Function to fetch address details from India Post API
    async function fetchAddressFromPincode(pincode) {
        try {
            const response = await fetch(`https://api.postalpincode.in/pincode/${pincode}`);
            const data = await response.json();
            // console.log('data---',data);
            
            if (data && data.length > 0 && data[0].Status === 'Success' && data[0].PostOffice && data[0].PostOffice.length > 0) {
                const postOffice = data[0].PostOffice[0];
                return {
                    postOffice: postOffice.Name,
                    city: postOffice.Block || postOffice.Division,
                    district: postOffice.District,
                    state: postOffice.State
                };
            } else {
                throw new Error('No data found for this pincode');
            }
        } catch (error) {
            console.error('Error fetching address details:', error);
            return null;
        }
    }
    
    // Function to auto-fill address fields
    function autoFillAddressFields(pincode, isCurrentAddress = false) {
        const prefix = isCurrentAddress ? 'current_' : '';
        
        // Show loading state
        const postOfficeField = document.getElementById(prefix + 'post_office');
        const cityField = document.getElementById(prefix + 'city_or_town');
        const districtField = document.getElementById(prefix + 'district');
        const stateField = document.getElementById(prefix + 'state');
        
        // Add loading class to fields
        const fields = [postOfficeField, cityField, districtField, stateField];
        fields.forEach(field => {
            if (field && !field.dataset.manuallyEdited) {
                field.classList.add('loading');
                field.value = 'Loading...';
            }
        });
        
        fetchAddressFromPincode(pincode).then(addressData => {
            if (addressData) {
                // Only auto-fill fields that haven't been manually edited
                if (postOfficeField && !postOfficeField.dataset.manuallyEdited) {
                    postOfficeField.value = addressData.postOffice;
                    postOfficeField.classList.remove('loading');
                    postOfficeField.classList.add('auto-filled');
                    postOfficeField.dispatchEvent(new Event('input'));
                }
                if (cityField && !cityField.dataset.manuallyEdited) {
                    cityField.value = addressData.city;
                    cityField.classList.remove('loading');
                    cityField.classList.add('auto-filled');
                    cityField.dispatchEvent(new Event('input'));
                }
                if (districtField && !districtField.dataset.manuallyEdited) {
                    districtField.value = addressData.district;
                    districtField.classList.remove('loading');
                    districtField.classList.add('auto-filled');
                    districtField.dispatchEvent(new Event('input'));
                }
                if (stateField && !stateField.dataset.manuallyEdited) {
                    stateField.value = addressData.state;
                    stateField.classList.remove('loading');
                    stateField.classList.add('auto-filled');
                    stateField.dispatchEvent(new Event('input'));
                }
                
                // Show success message
                // showToast('Address details auto-filled successfully!', 'success');
            } else {
                // Clear fields if API call failed (only if not manually edited)
                fields.forEach(field => {
                    if (field && !field.dataset.manuallyEdited) {
                        field.value = '';
                        field.classList.remove('loading');
                    }
                });
                
                // Show error message
                showToast('Could not fetch address details for this pincode. Please enter manually.', 'error');
            }
        }).catch(error => {
            // Handle network errors
            fields.forEach(field => {
                if (field && !field.dataset.manuallyEdited) {
                    field.value = '';
                    field.classList.remove('loading');
                }
            });
            
            showToast('Network error. Please check your connection and try again.', 'error');
        });
    }
    
    // Function to setup pincode auto-fill functionality
    function setupPincodeAutoFill() {
        const permanentPincodeField = document.getElementById('post_code');
        const currentPincodeField = document.getElementById('current_post_code');
        
        // Setup for permanent address pincode
        if (permanentPincodeField) {
            permanentPincodeField.addEventListener('blur', function() {
                const pincode = this.value.trim();
                if (pincode.length === 6 && /^\d{6}$/.test(pincode)) {
                    // Add a small delay to show the user that something is happening
                    setTimeout(() => {
                        autoFillAddressFields(pincode, false);
                    }, 100);
                }
            });
        }
        
        // Setup for current address pincode
        if (currentPincodeField) {
            currentPincodeField.addEventListener('blur', function() {
                const pincode = this.value.trim();
                if (pincode.length === 6 && /^\d{6}$/.test(pincode)) {
                    // Add a small delay to show the user that something is happening
                    setTimeout(() => {
                        autoFillAddressFields(pincode, true);
                    }, 100);
                }
            });
        }
    }
    
    // Function to update EMI when loan details change
    function updateEMI() {
        const loanAmountField = document.getElementById('loan_amount');
        const tenureField = document.getElementById('tenure_months');
        const interestField = document.getElementById('interest_rate');
        const emiField = document.getElementById('emi_amount');
        
        if (loanAmountField && tenureField && interestField && emiField) {
            // Clean the loan amount value and parse it
            let loanAmountStr = loanAmountField.value.replace(/,/g, '').replace(/[^\d.]/g, '');
            const loanAmount = parseFloat(loanAmountStr) || 0;
            // Get the numeric tenure value from the selected option
            const selectedOption = tenureField.options[tenureField.selectedIndex];
            // console.log(selectedOption)
            const tenure = selectedOption ? parseInt(selectedOption.dataset.tenureValue) : 0;
            const tenureUnit = selectedOption ? (selectedOption.dataset.tenureUnit) : '';
            // console.log(tenureUnit)
            const interestRate = parseFloat(interestField.value) || 0;
            
            // Clear EMI if any required value is missing or invalid
            if (loanAmount <= 0 || tenure <= 0 || interestRate <= 0 || isNaN(loanAmount) || isNaN(tenure) || isNaN(interestRate)) {
                emiField.value = '';
                return;
            }
            
            // Calculate EMI
            const emi = calculateEMI(loanAmount, interestRate, tenure, tenureUnit);
            
            // Check if calculation resulted in a valid number
            if (isNaN(emi) || emi <= 0) {
                emiField.value = '';
                return;
            }
            
            emiField.value = emi.toLocaleString('en-IN');
            
            // Optional: Show calculation details in console for debugging
            console.log(`EMI Calculation: Loan Amount: ₹${loanAmount.toLocaleString('en-IN')}, Tenure: ${tenure} months, Interest Rate: ${interestRate}%, EMI: ₹${emi.toLocaleString('en-IN')}`);
        }
    }
    
    // Initialize EMI calculator when DOM is loaded
    function initializeEMICalculator() {
        const tenureField = document.getElementById('tenure_months');
        const interestField = document.getElementById('interest_rate');
        const loanAmountField = document.getElementById('loan_amount');
        
        if (tenureField && interestField) {
            tenureField.addEventListener('change', function() {
                const val = this.value;
                if (tenureToInterest[val]) {
                    interestField.value = tenureToInterest[val];
                    // Update EMI after setting interest rate
                    updateEMI();
                } else {
                    interestField.value = '';
                    updateEMI();
                }
            });
        }
        
        // Add event listeners for EMI calculation
        if (loanAmountField) {
            loanAmountField.addEventListener('input', function() {
                // Remove all non-numeric characters except decimal point
                let value = this.value.replace(/[^\d.]/g, '');
                
                // Handle multiple decimal points - keep only the first one
                const parts = value.split('.');
                if (parts.length > 2) {
                    value = parts[0] + '.' + parts.slice(1).join('');
                }
                
                // Limit to 2 decimal places
                if (parts.length === 2 && parts[1].length > 2) {
                    value = parts[0] + '.' + parts[1].substring(0, 2);
                }
                
                // If value is empty or invalid, clear the field
                if (!value || value === '.' || isNaN(parseFloat(value))) {
                    this.value = '';
                    updateEMI();
                    return;
                }
                
                // Convert to number and format with commas
                const numValue = parseFloat(value);
                if (!isNaN(numValue) && numValue > 0) {
                    // Format with commas (no decimals for display)
                    this.value = Math.floor(numValue).toLocaleString('en-IN');
                } else {
                    this.value = '';
                }
                
                updateEMI();
            });
            
            // Also handle paste events
            loanAmountField.addEventListener('paste', function(e) {
                e.preventDefault();
                const pastedText = (e.clipboardData || window.clipboardData).getData('text');
                // Remove non-numeric characters and paste
                const cleanValue = pastedText.replace(/[^\d.]/g, '');
                this.value = cleanValue;
                this.dispatchEvent(new Event('input'));
            });
            
            // Handle focus events for better UX
            loanAmountField.addEventListener('focus', function() {
                // If field contains only invalid characters, clear it
                const currentValue = this.value.replace(/,/g, '');
                if (currentValue && (isNaN(parseFloat(currentValue)) || parseFloat(currentValue) <= 0)) {
                    this.value = '';
                }
            });
            
            // Handle blur events to ensure proper formatting
            loanAmountField.addEventListener('blur', function() {
                const value = this.value.replace(/,/g, '');
                if (value && !isNaN(parseFloat(value)) && parseFloat(value) > 0) {
                    // Ensure proper formatting on blur
                    this.value = Math.floor(parseFloat(value)).toLocaleString('en-IN');
                } else if (value && (isNaN(parseFloat(value)) || parseFloat(value) <= 0)) {
                    // Clear invalid values
                    this.value = '';
                }
                updateEMI();
            });
        }
        
        if (interestField) {
            interestField.addEventListener('input', updateEMI);
        }
        
        if (tenureField) {
            tenureField.addEventListener('change', updateEMI);
        }
    }
    
    // Utility: Format date/time as 'd F Y, H:i' in IST
    function formatDateTimeIST(dateInput) {
        // Accepts a Date object or a string
        let dateObj = (dateInput instanceof Date) ? dateInput : new Date(dateInput);
        // Convert to IST (UTC+5:30)
        let utc = dateObj.getTime() + (dateObj.getTimezoneOffset() * 60000);
        let istOffset = 5.5 * 60 * 60000;
        let istDate = new Date(utc + istOffset);
        // Format: 24 July 2024, 14:30
        const day = istDate.getDate().toString().padStart(2, '0');
        const month = istDate.toLocaleString('en-IN', { month: 'long' });
        const year = istDate.getFullYear();
        const hour = istDate.getHours().toString().padStart(2, '0');
        const minute = istDate.getMinutes().toString().padStart(2, '0');
        return `${day} ${month} ${year}, ${hour}:${minute}`;
    }
    
    // Make functions available globally if needed
    window.calculateEMI = calculateEMI;
    window.updateEMI = updateEMI;
    window.tenureToInterest = tenureToInterest;
    window.fetchAddressFromPincode = fetchAddressFromPincode;
    window.autoFillAddressFields = autoFillAddressFields;
    window.formatDateTimeIST = formatDateTimeIST;
    
    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function() {
            initializeEMICalculator();
            setupPincodeAutoFill();
            populateLoanCategorySelect();
            populateLoanTenureSelect();
        });
    } else {
        initializeEMICalculator();
        setupPincodeAutoFill();
        populateLoanCategorySelect();
        populateLoanTenureSelect();
    }

    // Dynamically populate the loan category select field
    function populateLoanCategorySelect() {
        const select = document.getElementById('loan_category');
        if (!select) return;
        // API endpoint for loan categories
        fetch('/agent/api/loan-category')
            .then(response => {
                if (!response.ok) throw new Error('Network response was not ok');
                return response.json();
            })
            .then(categories => {
                // Remove all options except the first (placeholder)
                select.options.length = 1;
                categories.forEach(cat => {
                    const option = document.createElement('option');
                    option.value = cat.id;
                    option.textContent = cat.name;
                    select.appendChild(option);
                });
            })
            .catch(error => {
                console.error('Error loading loan categories:', error);
            });
    }

    // Dynamically populate the loan tenure select field
    function populateLoanTenureSelect() {
        const select = document.getElementById('tenure_months');
        const interestField = document.getElementById('interest_rate');
        const interestIdField = document.getElementById('interest_rate_id');
        if (!select) return;
        fetch('/agent/api/loan-tenure')
            .then(response => {
                if (!response.ok) throw new Error('Network response was not ok');
                return response.json();
            })
            .then(tenures => {
                // Remove all options except the first (placeholder)
                select.options.length = 1;
                tenures.forEach(tenure => {
                    // console.log(tenure)
                    const option = document.createElement('option');
                    option.value = tenure.id; // Use tenure_id for form submission
                    option.textContent = tenure.display;
                    option.dataset.interestRate = tenure.interest_rate;
                    option.dataset.interestId = tenure.interest_id;
                    option.dataset.tenureValue = tenure.value; // Store numeric value for EMI calculation
                    option.dataset.tenureUnit  = tenure.unit;
                    select.appendChild(option);
                });
                // Update interest rate when tenure changes
                select.addEventListener('change', function() {
                    const selected = select.options[select.selectedIndex];
                    if (selected && selected.dataset.interestRate && interestField) {
                        interestField.value = selected.dataset.interestRate;
                        // Set the hidden field with the interest_id
                        if (interestIdField) {
                            interestIdField.value = selected.dataset.interestId || '';
                        }
                        updateEMI();
                    }
                });
            })
            .catch(error => {
                console.error('Error loading loan tenures:', error);
            });
    }
})();