module tb;
    reg [12:0] available, fg_request, ai_request;
    reg [15:0] room;
    wire [12:0] fg, ai;
    wire [15:0] remaining;
    d15_spend dut (.*);
    integer file, count, rc, n;
    integer f_expected, a_expected, r_expected;
    initial begin
        file = $fopen("build/spend.vec", "r");
        if (file == 0) $fatal(1, "missing build/spend.vec");
        rc = $fscanf(file, "%d", n);
        if (rc != 1 || n < 75000) $fatal(1, "missing vectors");
        for (count = 0; count < n; count = count+1) begin
            rc = $fscanf(file, "%d %d %d %d %d %d %d", available, room, fg_request,
                         ai_request, f_expected, a_expected, r_expected);
            if (rc != 7) $fatal(1, "invalid vector %0d", count);
            #1;
            if (fg !== f_expected || ai !== a_expected || remaining !== r_expected)
                $fatal(1, "vector %0d expected %0d %0d %0d saw %0d %0d %0d",
                       count, f_expected, a_expected, r_expected, fg, ai, remaining);
        end
        $display("PASS %0d dispatch transactions", count);
        $fclose(file);
        $finish;
    end
endmodule
