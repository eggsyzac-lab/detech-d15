// Simulation only. Each input line represents one edge, including idle and reset.
module tb_d15_admit;
    logic clk_i = 0;
    logic rst_ni, tick_i, valid_i;
    logic [7:0] age_ms_i, N_i;
    logic signed [15:0] temp_dC_i;
    logic [15:0] B_i, H_i, Q_i, cap_uJ_i, base_uJ_i;
    logic [31:0] D_i;
    wire [15:0] grant_o;
    wire hold_o, reduce_o, fault_o, infeasible_o, over_o;
    d15_admit dut (.*);

    logic [15:0] g;
    logic h, r, f, infeas, ov;
    logic [2:0] c;
    logic [23:0] prev;
    wire [23:0] result = {grant_o,hold_o,dut.cool_q,reduce_o,fault_o,infeasible_o,over_o};
    wire [23:0] golden = {g,h,c,r,f,infeas,ov};
    wire [31:0] s = {16'd0,B_i} - {16'd0,H_i};
    wire [31:0] capacity = {24'd0,N_i} * s;
    wire [31:0] free_fg = s - {16'd0,grant_o};
    wire [19:0] total = {4'd0,base_uJ_i} + {1'd0,grant_o,3'd0};
    integer fd, n, rows, accepted, resets, idle;
    string filename;
    initial begin
        if (!$value$plusargs("VECTORS=%s", filename))
            $fatal(1, "Missing +VECTORS=path");
        fd = $fopen(filename, "r");
        if (fd == 0) $fatal(1, "Could not open vectors");
        rows=0; accepted=0; resets=0; idle=0;
        while (!$feof(fd)) begin
            n = $fscanf(fd,"%d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d\n",
                        rst_ni,tick_i,valid_i,age_ms_i,temp_dC_i,B_i,H_i,D_i,N_i,
                        Q_i,cap_uJ_i,base_uJ_i,g,h,c,r,f,infeas,ov);
            if (n == 19) begin
                rows = rows + 1;
                if (rows == 1 && rst_ni) $fatal(1, "Expected initial reset");
                prev = result;
                #5 clk_i = 1;
                #1;
                assert (result === golden)
                    else $fatal(1, "Row %0d got %h expected %h",rows,result,golden);
                assert (!(hold_o || fault_o || infeasible_o || over_o) || grant_o == 0)
                    else $fatal(1,"Guard violation at row %0d",rows);
                if (!rst_ni) begin
                    resets = resets + 1;
                    assert (result === {16'd0,1'b1,3'd0,4'b1000})
                        else $fatal(1, "Reset precedence, row %0d", rows);
                end else if (!tick_i) begin
                    idle = idle + 1;
                    assert (result === prev) else $fatal(1,"Idle edge changed state");
                end else begin
                    accepted = accepted + 1;
                    if (!fault_o) begin
                        assert (grant_o <= Q_i && {16'd0,grant_o} <= s)
                            else $fatal(1, "Queue bound at row %0d",rows);
                        assert (base_uJ_i > cap_uJ_i || total <= {4'd0,cap_uJ_i})
                            else $fatal(1, "Budget bound at row %0d",rows);
                        assert (D_i > capacity || D_i <= capacity - {16'd0,grant_o})
                            else $fatal(1, "Deadline bound at row %0d",rows);
                        assert (grant_o == 0 || free_fg >= D_i || 4*free_fg >= 3*s)
                            else $fatal(1,"Floor bound at row %0d",rows);
                    end
                end
                #4 clk_i = 0;
            end else if (n != -1 || !$feof(fd)) $fatal(1, "Malformed input after %0d",rows);
        end
        $fclose(fd);
        if (!accepted || !resets || idle < 128) $fatal(1, "Incomplete stimuli");
        $display("PASS edges=%0d accepted=%0d reset=%0d idle=%0d",rows,accepted,resets,idle);
        $finish;
    end
endmodule
