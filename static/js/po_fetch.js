import { calculateLineTotal } from './po_totals.js'

export function fetchData(url, row){
    fetch(url)
    .then(response => response.json())
    .then(data => {
        if(data.error) return;
        
        const supplierInput = document.querySelector(".po-supplier input");

        row.querySelector("input[name$='part_description']").value = data.description;
        row.querySelector("input[name$='part_unit']").value = data.unit;
        row.querySelector("input[name$='part_price']").value = data.price;
        
        console.log("supplierInput:", supplierInput);
        console.log("supplierInput.value:", supplierInput.value);
        console.log("data.supplier:", data.supplier);
        
        if(supplierInput.value === "") {
            supplierInput.value = data.supplier.toUpperCase();
        };
        
        console.log(data.supplier);
        console.log(supplierInput.value);
        if (data.supplier.toUpperCase() !== supplierInput.value) {
            alert('Part number belongs to another supplier');
            row.querySelector('.part-number').value = "";
            row.querySelector("input[name$='part_description']").value = ""
            row.querySelector("input[name$='part_unit']").value = "";
            row.querySelector("input[name$='part_price']").value = "";
            return;
        }

        calculateLineTotal(row);
    });
};