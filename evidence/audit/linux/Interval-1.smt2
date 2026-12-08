; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x27 (* 1 gain)))
 (= ?x27 65)))
(assert
 (let ((?x47 (* 3 gain)))
 (= ?x47 177)))
(assert
 (let ((?x53 (* 6 gain)))
 (= ?x53 131)))
(assert
 (or (and (distinct (* 1 gain) 65) true) (and (distinct (* 2 gain) 111) true) (and (distinct (* 3 gain) 177) true) (and (distinct (* 4 gain) 261) true) (and (distinct (* 5 gain) 89) true) (and (distinct (* 6 gain) 131) true)))
(check-sat)
